"""
Comprehensive RBAC, Authentication, Privilege Escalation & Data Isolation Tests
across all 7 roles (SUPER_ADMIN, PLATFORM_ADMIN, ML_DATA_ADMIN, AGRONOMIST,
FIELD_OFFICER, MARKET_ANALYST, FARMER).
"""

from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase

from agriculture.models import Farm
from core.models import PasswordResetToken
from intelligence.models import ModelVersion


class RBACSecurityTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_agrisense")

    def _login(self, email: str, password: str) -> APIClient:
        client = APIClient()
        res = client.post("/api/core/auth/login/", {"email": email, "password": password}, format="json")
        self.assertEqual(res.status_code, 200, f"Login failed for {email}: {res.data}")
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return client

    def test_all_seven_role_dashboards_and_unauthorized_blocks(self):
        accounts = [
            ("superadmin@agrisense.local", "AgriSuper@2026", "SUPER_ADMIN"),
            ("platformadmin@agrisense.local", "AgriPlatform@2026", "PLATFORM_ADMIN"),
            ("mldataadmin@agrisense.local", "AgriML@2026", "ML_DATA_ADMIN"),
            ("agronomist@agrisense.local", "AgriExpert@2026", "AGRONOMIST"),
            ("fieldofficer@agrisense.local", "AgriField@2026", "FIELD_OFFICER"),
            ("marketanalyst@agrisense.local", "AgriMarket@2026", "MARKET_ANALYST"),
            ("farmer@agrisense.local", "AgriFarmer@2026", "FARMER"),
        ]
        for email, pwd, expected_role in accounts:
            c = self._login(email, pwd)
            ov = c.get("/api/intelligence/dashboard-overview/")
            self.assertEqual(ov.status_code, 200)
            self.assertEqual(ov.data["role"], expected_role)

        anon = APIClient()
        self.assertEqual(anon.get("/api/intelligence/dashboard-overview/").status_code, 401)
        self.assertEqual(anon.get("/api/agriculture/farms/").status_code, 401)
        self.assertEqual(anon.get("/api/core/audit-logs/").status_code, 401)

    def test_privilege_escalation_blocked(self):
        platform_admin = self._login("platformadmin@agrisense.local", "AgriPlatform@2026")
        farmer_client = self._login("farmer@agrisense.local", "AgriFarmer@2026")
        ml_admin = self._login("mldataadmin@agrisense.local", "AgriML@2026")

        users_res = platform_admin.get("/api/core/users/")
        self.assertEqual(users_res.status_code, 200)
        emails = [u["email"] for u in users_res.data["results"]]
        self.assertNotIn("superadmin@agrisense.local", emails)

        create_sa = platform_admin.post(
            "/api/core/users/",
            {
                "email": "roguesa@agrisense.local",
                "full_name": "Rogue SA",
                "password": "StrongPassword@2026",
                "role_code": "SUPER_ADMIN",
            },
            format="json",
        )
        self.assertEqual(create_sa.status_code, 403)
        self.assertEqual(platform_admin.get("/api/core/audit-logs/").status_code, 403)

        self.assertEqual(farmer_client.get("/api/core/users/").status_code, 403)
        self.assertEqual(farmer_client.get("/api/intelligence/datasets/").status_code, 403)
        self.assertEqual(farmer_client.get("/api/core/audit-logs/").status_code, 403)

        pending_mv = ModelVersion.objects.filter(status="PENDING_APPROVAL").first()
        self.assertIsNotNone(pending_mv)
        ml_approve = ml_admin.post(
            f"/api/intelligence/model-versions/{pending_mv.id}/approve_deployment/",
            {"decision": "APPROVE"},
            format="json",
        )
        self.assertEqual(ml_approve.status_code, 403)

        super_admin = self._login("superadmin@agrisense.local", "AgriSuper@2026")
        sa_approve = super_admin.post(
            f"/api/intelligence/model-versions/{pending_mv.id}/approve_deployment/",
            {"decision": "APPROVE"},
            format="json",
        )
        self.assertEqual(sa_approve.status_code, 200)
        self.assertEqual(sa_approve.data["status"], "APPROVED_DEPLOYED")

    def test_farmer_and_field_officer_data_isolation(self):
        farmer1 = self._login("farmer@agrisense.local", "AgriFarmer@2026")
        farmer2 = self._login("farmer2@agrisense.local", "AgriFarmer@2026")
        officer = self._login("fieldofficer@agrisense.local", "AgriField@2026")

        f2_farm = Farm.objects.get(farm_name="Tenali Chilli Block")
        f1_farm = Farm.objects.get(farm_name="Madannapet Black Cotton Plot")

        self.assertEqual(farmer1.get(f"/api/agriculture/farms/{f2_farm.id}/").status_code, 404)
        self.assertEqual(farmer2.get(f"/api/agriculture/farms/{f1_farm.id}/").status_code, 404)

        officer_farms = officer.get("/api/agriculture/farms/")
        self.assertEqual(officer_farms.status_code, 200)
        farm_names = [f["farm_name"] for f in officer_farms.data["results"]]
        self.assertIn("Madannapet Black Cotton Plot", farm_names)
        self.assertNotIn("Tenali Chilli Block", farm_names)
        self.assertEqual(officer.get(f"/api/agriculture/farms/{f2_farm.id}/").status_code, 404)

    def test_registration_password_reset_and_logout_flow(self):
        client = APIClient()
        reg = client.post(
            "/api/core/auth/register/",
            {
                "email": "newfarmer@agrisense.local",
                "full_name": "Kiran Kumar",
                "password": "KiranStrongPassword@2026",
                "state": "Telangana",
                "district": "Nalgonda",
            },
            format="json",
        )
        self.assertEqual(reg.status_code, 201)
        self.assertEqual(reg.data["user"]["primary_role"], "FARMER")

        fp = client.post("/api/core/auth/forgot-password/", {"email": "newfarmer@agrisense.local"}, format="json")
        self.assertEqual(fp.status_code, 200)
        token_obj = PasswordResetToken.objects.filter(user__email="newfarmer@agrisense.local", used=False).first()
        self.assertIsNotNone(token_obj)
        token = str(token_obj.token)

        rp = client.post(
            "/api/core/auth/reset-password/",
            {"token": token, "new_password": "UpdatedPassword@2026"},
            format="json",
        )
        self.assertEqual(rp.status_code, 200)

        relogin = self._login("newfarmer@agrisense.local", "UpdatedPassword@2026")
        out = relogin.post("/api/core/auth/logout/", {"refresh": reg.data["refresh"]}, format="json")
        self.assertEqual(out.status_code, 200)
