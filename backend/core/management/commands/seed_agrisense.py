"""
Management command to seed AgriSense Intelligence with RBAC roles, permissions,
development demo accounts for all 7 roles, Indian crops, farms, soil records,
mandi market prices, disease knowledge, ML model evaluation records, and bilingual advisories.
"""

import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from agriculture.models import (
    Crop,
    CropSeason,
    Farm,
    FarmAssignment,
    FarmerProfile,
    FarmingPlan,
    FieldInspection,
    SoilRecord,
)
from core.models import (
    Advisory,
    Notification,
    Permission,
    Role,
    RoleCode,
    RolePermission,
    SupportTicket,
    SystemConfiguration,
    User,
    UserRole,
)
from intelligence.models import (
    CommodityPrice,
    CropRecommendation,
    Dataset,
    DiseaseKnowledge,
    Market,
    MLModel,
    ModelVersion,
    YieldPrediction,
)
from ml.inference import predict_crop, predict_yield
from ml.pipeline import ARTIFACTS_DIR, DATASETS_DIR


ROLE_DEFINITIONS = [
    (RoleCode.SUPER_ADMIN, "Super Admin", 1, "Highest platform authority: users, security, ML deployment approval, system config."),
    (RoleCode.PLATFORM_ADMIN, "Platform Admin", 10, "Manages farmers, field officers, agronomists, verifications, announcements, tickets."),
    (RoleCode.ML_DATA_ADMIN, "ML & Data Science Admin", 20, "Manages datasets, EDA, model training, evaluation, and deployment requests."),
    (RoleCode.AGRONOMIST, "Agricultural Expert / Agronomist", 30, "Validates recommendations, reviews disease cases, publishes advisories & crop calendars."),
    (RoleCode.FIELD_OFFICER, "Field Officer", 40, "Registers assigned farmers, verifies farms, records soil tests & field inspections."),
    (RoleCode.MARKET_ANALYST, "Market Analyst", 50, "Maintains mandi prices, imports market data, runs price forecasting reports."),
    (RoleCode.FARMER, "Farmer", 70, "Manages personal farms, soil, weather, crop recommendations, yield, disease scans & irrigation."),
]

PERMISSIONS = [
    ("users.manage_all", "RBAC", "Create, update, suspend any user including admins"),
    ("users.manage_operations", "RBAC", "Manage farmers, field officers, and agronomists"),
    ("roles.assign", "RBAC", "Assign roles and granular permissions"),
    ("ml.train", "ML", "Upload datasets, clean data, train ML models"),
    ("ml.approve_deploy", "ML", "Approve or reject ML model deployments"),
    ("agronomy.validate", "Agronomy", "Validate crop recommendations and review disease cases"),
    ("agronomy.publish", "Agronomy", "Publish agricultural advisories and crop calendars"),
    ("field.inspect", "Field", "Verify assigned farms and submit field inspection reports"),
    ("market.manage", "Market", "Enter and import mandi commodity prices and forecasts"),
    ("farm.own_manage", "Farm", "Manage personal farms, soil records, and predictions"),
    ("system.audit", "Security", "View security audit logs and system configurations"),
]

ROLE_PERM_MAP = {
    RoleCode.SUPER_ADMIN: [p[0] for p in PERMISSIONS],
    RoleCode.PLATFORM_ADMIN: ["users.manage_operations", "agronomy.publish"],
    RoleCode.ML_DATA_ADMIN: ["ml.train"],
    RoleCode.AGRONOMIST: ["agronomy.validate", "agronomy.publish"],
    RoleCode.FIELD_OFFICER: ["field.inspect"],
    RoleCode.MARKET_ANALYST: ["market.manage"],
    RoleCode.FARMER: ["farm.own_manage"],
}

DEMO_ACCOUNTS = [
    ("superadmin@agrisense.local", "AgriSuper@2026", "Dr. Vikram Rao", RoleCode.SUPER_ADMIN, "Telangana", "Hyderabad", "en"),
    ("platformadmin@agrisense.local", "AgriPlatform@2026", "Ananya Sharma", RoleCode.PLATFORM_ADMIN, "Telangana", "Hyderabad", "en"),
    ("mldataadmin@agrisense.local", "AgriML@2026", "Karthik Reddy", RoleCode.ML_DATA_ADMIN, "Telangana", "Hyderabad", "en"),
    ("agronomist@agrisense.local", "AgriExpert@2026", "Dr. Padmavathi Devi", RoleCode.AGRONOMIST, "Andhra Pradesh", "Guntur", "te"),
    ("fieldofficer@agrisense.local", "AgriField@2026", "Srinivas Goud", RoleCode.FIELD_OFFICER, "Telangana", "Warangal", "te"),
    ("marketanalyst@agrisense.local", "AgriMarket@2026", "Meera Deshmukh", RoleCode.MARKET_ANALYST, "Maharashtra", "Nashik", "en"),
    ("farmer@agrisense.local", "AgriFarmer@2026", "Ramesh Naidu", RoleCode.FARMER, "Telangana", "Warangal", "te"),
    ("farmer2@agrisense.local", "AgriFarmer@2026", "Lakshmi Narayana", RoleCode.FARMER, "Andhra Pradesh", "Guntur", "te"),
]


class Command(BaseCommand):
    help = "Seed AgriSense Intelligence RBAC roles, demo accounts, crops, markets, and ML records."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Seeding RBAC Roles & Permissions...")
        role_objs = {}
        for code, name, level, desc in ROLE_DEFINITIONS:
            role, _ = Role.objects.update_or_create(
                code=code, defaults={"name": name, "hierarchy_level": level, "description": desc}
            )
            role_objs[code] = role

        perm_objs = {}
        for p_code, mod, desc in PERMISSIONS:
            perm, _ = Permission.objects.update_or_create(
                code=p_code, defaults={"module": mod, "description": desc}
            )
            perm_objs[p_code] = perm

        for r_code, p_list in ROLE_PERM_MAP.items():
            for p_code in p_list:
                RolePermission.objects.get_or_create(role=role_objs[r_code], permission=perm_objs[p_code])

        self.stdout.write("Seeding development-only demo accounts for all 7 roles...")
        users = {}
        for email, pwd, full_name, r_code, state, district, lang in DEMO_ACCOUNTS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "full_name": full_name,
                    "mobile_number": "+91-9848000000",
                    "preferred_language": lang,
                    "state": state,
                    "district": district,
                    "is_active": True,
                    "is_verified": True,
                    "email_verified": True,
                    "is_staff": r_code == RoleCode.SUPER_ADMIN,
                    "is_superuser": r_code == RoleCode.SUPER_ADMIN,
                },
            )
            if created:
                user.set_password(pwd)
                user.save()
            UserRole.objects.get_or_create(user=user, role=role_objs[r_code])
            users[email] = user

        # Farmer profiles & farms
        f1_user = users["farmer@agrisense.local"]
        f2_user = users["farmer2@agrisense.local"]
        officer = users["fieldofficer@agrisense.local"]
        agronomist = users["agronomist@agrisense.local"]
        super_admin = users["superadmin@agrisense.local"]

        fp1, _ = FarmerProfile.objects.get_or_create(
            user=f1_user,
            defaults={
                "state": "Telangana",
                "district": "Warangal",
                "mandal": "Narsampet",
                "village": "Madannapet",
                "verification_status": "VERIFIED",
                "verified_by": officer,
                "verified_at": timezone.now(),
            },
        )
        fp2, _ = FarmerProfile.objects.get_or_create(
            user=f2_user,
            defaults={
                "state": "Andhra Pradesh",
                "district": "Guntur",
                "mandal": "Tenali",
                "village": "Angalakuduru",
                "verification_status": "PENDING",
            },
        )

        farm1, _ = Farm.objects.get_or_create(
            farmer=fp1,
            farm_name="Madannapet Black Cotton Plot",
            defaults={
                "farm_area": 4.5,
                "area_unit": "ACRES",
                "soil_type": "Black",
                "irrigation_type": "Drip",
                "latitude": 17.928,
                "longitude": 79.895,
                "water_availability": "MODERATE",
                "cultivation_status": "ACTIVE_CROP",
                "current_crop": "Cotton",
                "verification_status": "VERIFIED",
                "verified_by": officer,
            },
        )
        farm1_b, _ = Farm.objects.get_or_create(
            farmer=fp1,
            farm_name="Narsampet Canal Paddy Field",
            defaults={
                "farm_area": 2.0,
                "area_unit": "HECTARES",
                "soil_type": "Alluvial",
                "irrigation_type": "Canal",
                "latitude": 17.934,
                "longitude": 79.901,
                "water_availability": "ABUNDANT",
                "cultivation_status": "ACTIVE_CROP",
                "current_crop": "Rice",
                "verification_status": "PENDING",
            },
        )
        farm2, _ = Farm.objects.get_or_create(
            farmer=fp2,
            farm_name="Tenali Chilli Block",
            defaults={
                "farm_area": 3.0,
                "area_unit": "ACRES",
                "soil_type": "Red",
                "irrigation_type": "Borewell",
                "latitude": 16.242,
                "longitude": 80.644,
                "water_availability": "MODERATE",
                "cultivation_status": "ACTIVE_CROP",
                "current_crop": "Chilli",
                "verification_status": "PENDING",
            },
        )

        # Assign ONLY Farmer 1 to Field Officer (Farmer 2 stays unassigned for strict isolation testing)
        FarmAssignment.objects.get_or_create(
            field_officer=officer,
            farmer=fp1,
            farm=farm1,
            defaults={"assigned_district": "Warangal", "assigned_village": "Madannapet"},
        )

        if not SoilRecord.objects.filter(farm=farm1).exists():
            SoilRecord.objects.create(
                farm=farm1,
                recorded_by=officer,
                nitrogen=92,
                phosphorus=44,
                potassium=41,
                ph=6.8,
                electrical_conductivity=0.42,
                organic_carbon=0.68,
                soil_type="Black",
                moisture_percent=29.0,
                temperature_c=26.5,
                measurement_source="LABORATORY",
                suitability_summary={"health_score": 88, "recommendations": ["Balanced NPK profile for Kharif Cotton/Maize."]},
            )
            SoilRecord.objects.create(
                farm=farm2,
                recorded_by=f2_user,
                nitrogen=88,
                phosphorus=50,
                potassium=52,
                ph=6.5,
                soil_type="Red",
                measurement_source="ESTIMATED",
                suitability_summary={"health_score": 82, "recommendations": ["Field estimated values — schedule lab test."]},
            )

        if not FieldInspection.objects.filter(farm=farm1).exists():
            FieldInspection.objects.create(
                field_officer=officer,
                farm=farm1,
                inspection_date=date.today() - timedelta(days=3),
                crop_observed="Cotton (Flowering stage)",
                observations="Drip lines functioning well. Minor aphid presence noticed on border rows; advised neem spray.",
                soil_condition_notes="Good moisture retention in Black Cotton soil.",
                verification_recommended=True,
                status="VERIFIED",
            )

        if not FarmingPlan.objects.filter(farmer=fp1).exists():
            FarmingPlan.objects.create(
                farmer=fp1,
                farm=farm1,
                title="Rabi Maize Rotation Plan",
                crop_name="Maize",
                season="Rabi",
                target_sowing_date=date.today() + timedelta(days=15),
                expected_yield_t_per_ha=4.1,
                notes="Apply basal DAP + vermicompost after Cotton harvest.",
            )

        # Crops & Crop Calendars
        self.stdout.write("Seeding Indian Crops & Seasonal Calendars...")
        crop_catalog = [
            ("Rice", "వరి (Paddy)", "Oryza sativa", "Cereal", "Kharif, Rabi", 115, 145, "1100-1400 mm", 5.5, 7.0, "Alluvial, Clay, Loamy"),
            ("Cotton", "పత్తి", "Gossypium hirsutum", "Fiber", "Kharif", 150, 180, "700-1000 mm", 6.0, 8.0, "Black, Alluvial, Red"),
            ("Maize", "మొక్కజొన్న", "Zea mays", "Cereal", "Kharif, Rabi", 95, 115, "500-750 mm", 5.8, 7.2, "Loamy, Alluvial, Red"),
            ("Chilli", "మిరప", "Capsicum annuum", "Spice", "Kharif, Rabi", 130, 165, "600-850 mm", 6.0, 7.0, "Black, Red, Loamy"),
            ("Turmeric", "పసుపు", "Curcuma longa", "Spice", "Kharif", 210, 250, "1200-1500 mm", 5.5, 6.8, "Red, Loamy, Alluvial"),
            ("Wheat", "గోధుమ", "Triticum aestivum", "Cereal", "Rabi", 110, 135, "450-650 mm", 6.0, 7.5, "Alluvial, Loamy, Black"),
            ("Groundnut", "వేరుశనగ", "Arachis hypogaea", "Oilseed", "Kharif, Rabi", 100, 125, "500-700 mm", 6.0, 7.0, "Sandy, Red, Loamy"),
            ("Chickpea", "శనగలు", "Cicer arietinum", "Pulse", "Rabi", 95, 120, "350-500 mm", 6.2, 7.8, "Black, Loamy"),
            ("Soybean", "సోయాబీన్", "Glycine max", "Oilseed", "Kharif", 95, 115, "600-800 mm", 6.0, 7.0, "Black, Loamy"),
            ("Sugarcane", "చెరకు", "Saccharum officinarum", "Cash Crop", "Kharif, Rabi", 300, 365, "1500-2200 mm", 6.0, 7.5, "Alluvial, Loamy, Black"),
        ]
        for cname, cte, bot, cat, seas, dmin, dmax, water, pmin, pmax, soils in crop_catalog:
            c_obj, _ = Crop.objects.update_or_create(
                name=cname,
                defaults={
                    "name_te": cte,
                    "botanical_name": bot,
                    "category": cat,
                    "growing_seasons": seas,
                    "duration_days_min": dmin,
                    "duration_days_max": dmax,
                    "water_requirement_mm": water,
                    "ideal_ph_min": pmin,
                    "ideal_ph_max": pmax,
                    "ideal_soil_types": soils,
                    "description": f"Major Indian {cat.lower()} crop suited to {soils} soils across {seas} seasons.",
                    "guidelines": "Perform soil testing prior to basal fertilization and adopt IPM pest monitoring.",
                },
            )
            primary_season = seas.split(",")[0].strip()
            CropSeason.objects.get_or_create(
                crop=c_obj,
                season_name=primary_season,
                state="Telangana & Andhra Pradesh",
                defaults={
                    "sowing_months": "June - July" if primary_season == "Kharif" else "October - November",
                    "harvesting_months": "October - December" if primary_season == "Kharif" else "February - March",
                    "practices": "Maintain recommended plant spacing, timely weeding, and critical-stage irrigation.",
                },
            )

        # Disease Knowledge
        disease_kb = [
            ("Rice___Healthy", "Rice", "Healthy", True, "Uniform green leaf blade without necrotic lesions or chlorosis.", "Continue balanced NPK fertilization and periodic field scouting.", "Routine seasonal check only.", "LOW"),
            ("Rice___Leaf_Blast", "Rice", "Leaf Blast", False, "Spindle-shaped spots with grey centers and brown margins on leaves.", "Avoid excess nitrogen; drain standing water temporarily; consult agronomist for tricyclazole/azoxystrobin dosage.", "Consult immediately if lesions spread rapidly across tillers.", "HIGH"),
            ("Rice___Brown_Spot", "Rice", "Brown Spot", False, "Circular to oval dark-brown spots scattered across the leaf blade.", "Address potassium/silicon deficiency and use certified treated seed.", "Consult when >15% leaf area shows spotting.", "MODERATE"),
            ("Tomato___Healthy", "Tomato", "Healthy", True, "Deep green foliage free of concentric rings or bacterial specks.", "Maintain drip schedule and balanced calcium nutrition.", "Routine monitoring.", "LOW"),
            ("Tomato___Early_Blight", "Tomato", "Early Blight", False, "Concentric dark brown rings ('target spots') with yellow halos on older leaves.", "Prune lower infected leaves, avoid overhead irrigation, and apply recommended copper/mancozeb schedule per expert guidance.", "Consult agronomist before flowering stage spraying.", "HIGH"),
            ("Tomato___Bacterial_Spot", "Tomato", "Bacterial Spot", False, "Small water-soaked dark greasy spots on leaves and fruit.", "Avoid working in wet foliage, sanitize tools, and remove severely infected plants.", "Consult expert if spread accelerates after rain.", "MODERATE"),
            ("Cotton___Healthy", "Cotton", "Healthy", True, "Broad green lobes without curling, reddening, or angular blight.", "Continue drip fertigation and pheromone trap monitoring.", "Routine scouting.", "LOW"),
            ("Cotton___Leaf_Blight", "Cotton", "Leaf Blight", False, "Irregular brown necrotic patches along leaf margins and interveinal areas.", "Improve field drainage, balance potash, and consult agronomist for targeted foliar management.", "Consult expert if boll retention is affected.", "HIGH"),
        ]
        for key, crop, dis, healthy, symp, mgmt, when, sev in disease_kb:
            DiseaseKnowledge.objects.update_or_create(
                class_key=key,
                defaults={
                    "crop_name": crop,
                    "disease_name": dis,
                    "is_healthy": healthy,
                    "symptoms": symp,
                    "management_practices": mgmt,
                    "when_to_consult_expert": when,
                    "severity_level": sev,
                },
            )

        # Mandi Market Prices (seed recent 45 days from curated CSV for snappy queries & forecasting)
        if not CommodityPrice.objects.exists():
            self.stdout.write("Seeding Mandi Market Prices from datasets/mandi_prices_india.csv...")
            df_m = pd.read_csv(DATASETS_DIR / "mandi_prices_india.csv")
            df_m["price_date_dt"] = pd.to_datetime(df_m["price_date"]).dt.date
            cutoff = df_m["price_date_dt"].max() - timedelta(days=45)
            recent_df = df_m[df_m["price_date_dt"] >= cutoff]
            market_cache = {}
            objs = []
            for _, r in recent_df.iterrows():
                m_name = str(r["market_name"])
                if m_name not in market_cache:
                    mkt, _ = Market.objects.get_or_create(
                        name=m_name,
                        defaults={"state": str(r["state"]), "district": str(r["district"])},
                    )
                    market_cache[m_name] = mkt
                objs.append(
                    CommodityPrice(
                        market=market_cache[m_name],
                        commodity=str(r["commodity"]),
                        variety=str(r["variety"]),
                        price_date=r["price_date_dt"],
                        min_price_inr=float(r["min_price_inr"]),
                        max_price_inr=float(r["max_price_inr"]),
                        modal_price_inr=float(r["modal_price_inr"]),
                        arrivals_tonnes=float(r["arrivals_tonnes"]),
                        price_type="ACTUAL_REPORTED",
                        data_source="HISTORICAL_REFERENCE_DATASET",
                    )
                )
            CommodityPrice.objects.bulk_create(objs, ignore_conflicts=True)

        # ML Datasets & ModelVersions from real trained evaluation JSONs
        self.stdout.write("Registering ML Models & Evaluation Artifacts...")
        ml_admin = users["mldataadmin@agrisense.local"]
        model_specs = [
            ("CropRecommendationEngine", "CROP_RECOMMENDATION", "RandomForestClassifier", "crop_evaluation.json", "crop_recommendation.csv"),
            ("CropYieldRegressor", "YIELD_PREDICTION", "HistGradientBoostingRegressor", "yield_evaluation.json", "crop_yield_india.csv"),
            ("PlantDiseaseVisionNet", "DISEASE_DETECTION", "RandomForest_VisionFeatures", "disease_evaluation.json", "plant_disease_metadata.csv"),
            ("MandiPriceForecaster", "PRICE_FORECASTING", "RidgeTimeSeries", "price_evaluation.json", "mandi_prices_india.csv"),
        ]
        for m_name, task_type, algo, eval_file, ds_file in model_specs:
            ds_path = DATASETS_DIR / ds_file
            if ds_path.exists() and not Dataset.objects.filter(name=ds_file).exists():
                df_ds = pd.read_csv(ds_path)
                Dataset.objects.create(
                    name=ds_file,
                    task_type=task_type,
                    file_path=str(ds_path),
                    row_count=len(df_ds),
                    column_count=len(df_ds.columns),
                    missing_count=int(df_ds.isna().sum().sum()),
                    duplicate_count=int(df_ds.duplicated().sum()),
                    uploaded_by=ml_admin,
                )
            ml_obj, _ = MLModel.objects.get_or_create(
                name=m_name, defaults={"task_type": task_type, "algorithm": algo}
            )
            eval_path = ARTIFACTS_DIR / eval_file
            metrics = {}
            comp = {}
            if eval_path.exists():
                with open(eval_path, "r", encoding="utf-8") as fh:
                    ev_data = json.load(fh)
                    sel = ev_data.get("selected_model", algo)
                    metrics = ev_data.get("model_comparison", {}).get(sel, {})
                    comp = ev_data.get("model_comparison", {})
            ModelVersion.objects.get_or_create(
                ml_model=ml_obj,
                version_tag="v1.0.0",
                defaults={
                    "artifact_path": str(ARTIFACTS_DIR),
                    "status": "APPROVED_DEPLOYED",
                    "trained_by": ml_admin,
                    "approved_by": super_admin,
                    "approved_at": timezone.now(),
                    "metrics_summary": metrics,
                    "model_comparison": comp,
                    "drift_status": "HEALTHY",
                },
            )
        # Add one staging candidate pending Super Admin approval
        crop_ml = MLModel.objects.get(name="CropRecommendationEngine")
        ModelVersion.objects.get_or_create(
            ml_model=crop_ml,
            version_tag="v1.1.0-rc1",
            defaults={
                "artifact_path": str(ARTIFACTS_DIR / "crop_recommender.joblib"),
                "status": "PENDING_APPROVAL",
                "trained_by": ml_admin,
                "metrics_summary": {"accuracy": 0.953, "f1_macro": 0.9525},
                "drift_status": "HEALTHY",
            },
        )

        # Sample real ML predictions for Farmer 1 using trained inference engine
        if not CropRecommendation.objects.filter(user=f1_user).exists():
            c_pred = predict_crop(
                {"N": 90, "P": 42, "K": 43, "temperature": 25, "humidity": 78, "ph": 6.5, "rainfall": 100, "soil_type": "Loamy", "season": "Kharif"}
            )
            CropRecommendation.objects.create(
                user=f1_user,
                farm=farm1,
                input_params={"N": 90, "P": 42, "K": 43, "temperature": 25, "humidity": 78, "ph": 6.5, "rainfall": 100, "soil_type": "Loamy", "season": "Kharif"},
                top_crop=c_pred["top_crop"],
                confidence_percent=c_pred["top_confidence_percent"],
                ranked_crops=c_pred["recommendations"],
                contributing_features=c_pred["contributing_features"],
                limitations=c_pred["limitations"],
                model_name=c_pred["model_name"],
                model_version=c_pred["model_version"],
            )
        if not YieldPrediction.objects.filter(user=f1_user).exists():
            y_pred = predict_yield(
                {"state": "Telangana", "crop": "Cotton", "season": "Kharif", "soil_type": "Black", "N": 92, "P": 44, "K": 41, "ph": 6.8, "rainfall": 90, "temperature": 27, "humidity": 66, "irrigation_available": 1, "area_ha": farm1.area_ha, "historical_regional_yield": 2.1}
            )
            YieldPrediction.objects.create(
                user=f1_user,
                farm=farm1,
                crop_name="Cotton",
                season="Kharif",
                area_ha=farm1.area_ha,
                input_params={"state": "Telangana", "crop": "Cotton"},
                predicted_yield_t_per_ha=y_pred["predicted_yield_t_per_ha"],
                estimated_total_tonnes=y_pred["estimated_total_production_tonnes"],
                confidence_interval=y_pred["confidence_interval_90_t_per_ha"],
                historical_regional_yield=y_pred["historical_regional_yield_t_per_ha"],
                influencing_factors=y_pred["influencing_factors"],
                limitations=y_pred["limitations"],
                model_name=y_pred["model_name"],
                model_version=y_pred["model_version"],
            )

        # Bilingual Advisories & Announcements
        if not Advisory.objects.exists():
            Advisory.objects.create(
                author=agronomist,
                title="Rabi Sowing Window & Soil Moisture Advisory — Telangana & AP",
                title_te="రబీ విత్తన సమయం మరియు నేల తేమ సలహా — తెలంగాణ & ఆంధ్రప్రదేశ్",
                summary="Optimal soil testing and pre-sowing irrigation practices for Rabi Maize, Chickpea, and Groundnut.",
                content="Farmers preparing fields after Kharif harvest should collect composite soil samples (0-15 cm depth) before applying basal DAP. Maintain optimal moisture for uniform germination.",
                content_te="ఖరీఫ్ కోత తర్వాత రబీ పంటలకు సిద్ధమవుతున్న రైతులు ఎరువులు వేసే ముందు మట్టి పరీక్ష చేయించుకోవాలి.",
                crop_name="Maize",
                state="Telangana",
                season="Rabi",
                category="ANNOUNCEMENT",
                is_announcement=True,
                is_published=True,
            )
            Advisory.objects.create(
                author=agronomist,
                title="Integrated Pest Management for Cotton & Chilli Boll/Leaf Protection",
                title_te="పత్తి మరియు మిరప పంటలలో సమగ్ర సస్యరక్షణ చర్యలు",
                summary="Use pheromone traps and neem oil (1500 ppm) early to avoid indiscriminate chemical sprays.",
                content="Install 4-5 pheromone traps per acre for pink bollworm monitoring. Spray neem seed kernel extract before resorting to chemical sprays, and consult a certified agronomist when threshold is crossed.",
                content_te="ఎకరానికి 4-5 ఫెరమోన్ ఎరలు అమర్చి పురుగుల ఉధృతిని గమనించండి. ప్రారంభ దశలో వేప నూనె పిచికారీ ఉపయోగించండి.",
                crop_name="Cotton",
                state="Telangana",
                season="Kharif",
                category="PEST_DISEASE",
                is_announcement=False,
                is_published=True,
            )
            Advisory.objects.create(
                author=agronomist,
                title="Drip Fertigation & Rain-Adjusted Irrigation Scheduling",
                title_te="డ్రిప్ ద్వారా ఎరువులు మరియు వర్షాధార నీటి యాజమాన్యం",
                summary="Save up to 35% groundwater by scheduling irrigation around 5-day rainfall forecasts.",
                content="Check AgriSense Weather Intelligence before running borewells. When >15 mm rainfall is forecasted within 48 hours, defer irrigation cycles and avoid foliar sprays.",
                content_te="రాబోయే 48 గంటల్లో 15 మి.మీ కంటే ఎక్కువ వర్ష సూచన ఉంటే నీటి తడులను వాయిదా వేయండి.",
                crop_name="Chilli",
                state="Andhra Pradesh",
                season="Rabi",
                category="IRRIGATION",
                is_announcement=False,
                is_published=True,
            )

        if not SupportTicket.objects.exists():
            SupportTicket.objects.create(
                created_by=f1_user,
                subject="Requesting verification for Narsampet Canal Paddy Field",
                description="Added second farm block (2.0 hectares); kindly schedule field officer inspection.",
                status="OPEN",
                priority="MEDIUM",
            )

        if not Notification.objects.filter(recipient=f1_user).exists():
            Notification.objects.create(
                recipient=f1_user,
                title="Soil Health Card Analyzed",
                message="Your Madannapet Black Cotton Plot soil record scored 88/100.",
                category="ACCOUNT_VERIFICATION",
                severity="INFO",
                link="/app/soil",
            )

        SystemConfiguration.objects.get_or_create(
            key="WEATHER_PROVIDER_MODE",
            defaults={"value": "DEMO_MODE", "category": "WEATHER_API", "description": "Set WEATHER_API_KEY in .env for OpenWeatherMap live feed."},
        )
        SystemConfiguration.objects.get_or_create(
            key="LOGIN_MAX_ATTEMPTS",
            defaults={"value": "5", "category": "SECURITY", "description": "Failed login threshold before 10-minute lockout."},
        )

        self.stdout.write(self.style.SUCCESS("AgriSense Intelligence database seeded successfully!"))
