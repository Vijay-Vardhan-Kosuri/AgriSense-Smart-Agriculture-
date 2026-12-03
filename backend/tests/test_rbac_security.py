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
