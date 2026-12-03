"""
Integration tests for ML Crop Recommendation, Yield Prediction, CV Plant Disease Detection,
Smart Irrigation, Soil Analysis, Market Forecasting, File Validation, and PDF/CSV Exports.
"""

from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase

from agriculture.models import Farm
from ml.pipeline import DATASETS_DIR


class ModulesAndMLTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_agrisense")

    def _login(self, email: str, password: str) -> APIClient:
        client = APIClient()
        res = client.post("/api/core/auth/login/", {"email": email, "password": password}, format="json")
        self.assertEqual(res.status_code, 200)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return client

    def test_ml_crop_recommendation_and_yield_prediction_endpoints(self):
        farmer = self._login("farmer@agrisense.local", "AgriFarmer@2026")
        farm = Farm.objects.get(farm_name="Madannapet Black Cotton Plot")

        crop_res = farmer.post(
            "/api/intelligence/crop-recommendations/",
            {
                "farm": farm.id,
                "N": 90,
                "P": 42,
                "K": 43,
                "temperature": 25,
                "humidity": 75,
                "ph": 6.5,
                "rainfall": 100,
                "soil_type": "Loamy",
                "season": "Kharif",
            },
            format="json",
        )
        self.assertEqual(crop_res.status_code, 201)
        self.assertTrue(crop_res.data["top_crop"])
        self.assertEqual(len(crop_res.data["ranked_crops"]), 5)

        bad_crop = farmer.post("/api/intelligence/crop-recommendations/", {"N": 90}, format="json")
        self.assertEqual(bad_crop.status_code, 400)

        yield_res = farmer.post(
            "/api/intelligence/yield-predictions/",
            {
                "farm": farm.id,
                "state": "Telangana",
                "crop": "Cotton",
                "season": "Kharif",
                "soil_type": "Black",
                "N": 92,
                "P": 44,
                "K": 41,
                "ph": 6.8,
                "rainfall": 90,
                "temperature": 27,
                "humidity": 66,
                "irrigation_available": True,
                "area_ha": 1.82,
            },
            format="json",
        )
        self.assertEqual(yield_res.status_code, 201)
        self.assertGreater(yield_res.data["predicted_yield_t_per_ha"], 0)
        self.assertIn("disclaimer", yield_res.data)

    def test_disease_detection_and_upload_validation(self):
        farmer = self._login("farmer@agrisense.local", "AgriFarmer@2026")
        agronomist = self._login("agronomist@agrisense.local", "AgriExpert@2026")

        bad_file = SimpleUploadedFile("script.exe", b"not-an-image", content_type="application/octet-stream")
        bad_res = farmer.post("/api/intelligence/disease-detections/", {"leaf_image": bad_file}, format="multipart")
        self.assertEqual(bad_res.status_code, 400)

        sample_img_path = Path(DATASETS_DIR) / "leaf_samples" / "Rice___Leaf_Blast" / "specimen_000.png"
        with open(sample_img_path, "rb") as fh:
            good_file = SimpleUploadedFile("leaf.png", fh.read(), content_type="image/png")
        good_res = farmer.post("/api/intelligence/disease-detections/", {"leaf_image": good_file}, format="multipart")
        self.assertEqual(good_res.status_code, 201)
        self.assertIn(good_res.data["detected_crop"], {"Rice", "Tomato", "Cotton"})
        det_id = good_res.data["id"]

        rev = agronomist.post(
            f"/api/intelligence/disease-detections/{det_id}/agronomist_review/",
            {"agronomist_notes": "Verified blast spots on leaf sample."},
            format="json",
        )
        self.assertEqual(rev.status_code, 200)
        self.assertTrue(rev.data["agronomist_reviewed"])

    def test_irrigation_weather_market_forecast_and_pdf_exports(self):
        farmer = self._login("farmer@agrisense.local", "AgriFarmer@2026")
        analyst = self._login("marketanalyst@agrisense.local", "AgriMarket@2026")
        farm = Farm.objects.get(farm_name="Madannapet Black Cotton Plot")

        w_res = farmer.get(f"/api/agriculture/weather/?farm_id={farm.id}")
        self.assertEqual(w_res.status_code, 200)
        self.assertIn("is_demo_mode", w_res.data)

        irr = farmer.post(
            "/api/agriculture/irrigation/",
            {
                "farm": farm.id,
                "crop_name": "Cotton",
                "growth_stage": "Flowering",
                "soil_moisture_percent": 20,
                "soil_type": "Black",
                "temperature_c": 31,
                "humidity_percent": 52,
                "rainfall_history_mm": 0,
                "forecast_rainfall_mm": 0,
                "irrigation_method": "Drip",
            },
            format="json",
        )
        self.assertEqual(irr.status_code, 201)
        self.assertGreater(irr.data["estimated_water_mm"], 0)

        fc = farmer.get("/api/intelligence/market-prices/forecast/?commodity=Cotton&days=7")
        self.assertEqual(fc.status_code, 200)
        self.assertEqual(len(fc.data["forecasted_future"]), 7)
        self.assertEqual(fc.data["forecasted_future"][0]["price_type"], "FORECASTED_FUTURE_PRICE")

        self.assertEqual(farmer.post("/api/intelligence/market-prices/", {}, format="json").status_code, 403)
        pdf_resp = analyst.get("/api/intelligence/market-prices/export_comparison/?format=pdf")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))
