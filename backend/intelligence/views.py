"""
REST API Views for ML Crop Recommendation, Yield Prediction, CV Plant Disease Detection,
Mandi Market Intelligence & Price Forecasting, Dataset/Model Governance, and Role Dashboards.
"""

from __future__ import annotations

import os
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.db.models import Avg, Count, Max, Min
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from agriculture.models import Farm, FarmAssignment, FarmerProfile, FieldInspection, IrrigationRecommendation, SoilRecord
from core.audit import log_audit_event
from core.models import Advisory, AuditLog, Notification, RoleCode, SupportTicket, User
from core.permissions import IsSuperAdmin, require_roles
from core.reports import build_csv_response, build_pdf_response
from intelligence.models import (
    CommodityPrice,
    CropRecommendation,
    Dataset,
    DiseaseDetection,
    DiseaseKnowledge,
    Market,
    MLModel,
    ModelEvaluation,
    ModelVersion,
    PredictionLog,
    PriceForecast,
    YieldPrediction,
)
from intelligence.serializers import (
    CommodityPriceSerializer,
    CropRecommendationSerializer,
    DatasetSerializer,
    DiseaseDetectionSerializer,
    DiseaseKnowledgeSerializer,
    MarketSerializer,
    MLModelSerializer,
    ModelVersionSerializer,
    PredictionLogSerializer,
    PriceForecastSerializer,
    YieldPredictionSerializer,
)
from ml.inference import (
    clear_artifact_cache,
    forecast_series,
    get_evaluation_summary,
    predict_crop,
    predict_disease,
    predict_yield,
)
from ml.pipeline import DATASETS_DIR, clean_tabular_dataset, inspect_dataframe
from ml.train_crop_model import train_crop_recommendation
from ml.train_disease_model import train_disease_model
from ml.train_price_forecast import train_price_forecasting
from ml.train_yield_model import train_yield_prediction


def _validate_farm_access(user: User, farm_id):
    if not farm_id:
        return None
    farm = Farm.objects.select_related("farmer__user").filter(id=farm_id).first()
    if not farm:
        raise ValidationError("Selected farm not found.")
    if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST):
        return farm
    if user.has_role(RoleCode.FIELD_OFFICER):
        if FarmAssignment.objects.filter(field_officer=user, farmer=farm.farmer, is_active=True).exists():
            return farm
        raise PermissionDenied("Cannot access unassigned farm.")
    if farm.farmer.user != user:
        raise PermissionDenied("Farmers can only run predictions on their own farms.")
    return farm


class CropRecommendationViewSet(viewsets.ModelViewSet):
    serializer_class = CropRecommendationSerializer
    permission_classes = [
        require_roles(
            RoleCode.SUPER_ADMIN,
            RoleCode.PLATFORM_ADMIN,
            RoleCode.AGRONOMIST,
            RoleCode.FIELD_OFFICER,
            RoleCode.FARMER,
        )
    ]

    def get_queryset(self):
        user = self.request.user
        qs = CropRecommendation.objects.select_related("user", "farm").all()
        if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST):
            return qs
        if user.has_role(RoleCode.FIELD_OFFICER):
            farmer_ids = FarmAssignment.objects.filter(
                field_officer=user, is_active=True
            ).values_list("farmer__user_id", flat=True)
            return qs.filter(user_id__in=farmer_ids)
        return qs.filter(user=user)

    def create(self, request, *args, **kwargs):
        farm = _validate_farm_access(request.user, request.data.get("farm"))
        t0 = time.perf_counter()
        try:
            result = predict_crop(request.data, top_k=5)
        except ValueError as exc:
            raise ValidationError(str(exc))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        rec = CropRecommendation.objects.create(
            user=request.user,
            farm=farm,
            input_params={
                k: request.data.get(k)
                for k in ["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "soil_type", "season"]
            },
            top_crop=result["top_crop"],
            confidence_percent=result["top_confidence_percent"],
            ranked_crops=result["recommendations"],
            contributing_features=result["contributing_features"],
            limitations=result["limitations"],
            model_name=result["model_name"],
            model_version=result["model_version"],
        )
        mv = ModelVersion.objects.filter(ml_model__task_type="CROP_RECOMMENDATION", status="APPROVED_DEPLOYED").first()
        PredictionLog.objects.create(
            model_version=mv,
            user=request.user,
            task_type="CROP_RECOMMENDATION",
            latency_ms=latency_ms,
            confidence_score=result["top_confidence_percent"],
            input_summary={"top_crop": result["top_crop"]},
        )
        log_audit_event(
            request,
            action="CROP_RECOMMENDATION_GENERATED",
            resource_type="CropRecommendation",
            resource_id=str(rec.id),
            details={"top_crop": rec.top_crop, "confidence": rec.confidence_percent},
        )
        return Response(CropRecommendationSerializer(rec).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.AGRONOMIST)])
    def validate_recommendation(self, request, pk=None):
        rec = self.get_object()
        rec.agronomist_validated = bool(request.data.get("agronomist_validated", True))
        rec.flagged_inaccurate = bool(request.data.get("flagged_inaccurate", False))
        rec.validation_notes = request.data.get("validation_notes", "")
        rec.validated_by = request.user
        rec.save()
        log_audit_event(
            request,
            action="CROP_RECOMMENDATION_REVIEWED",
            resource_type="CropRecommendation",
            resource_id=str(rec.id),
            details={"flagged": rec.flagged_inaccurate},
        )
        return Response(CropRecommendationSerializer(rec).data)

    @action(detail=True, methods=["get"])
    def export_report(self, request, pk=None):
        rec = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        rows = [
            [r["rank"], r["crop"], f"{r['confidence_percent']}%", r["suitability_band"]]
            for r in rec.ranked_crops
        ]
        if fmt == "csv":
            return build_csv_response(f"crop_rec_{rec.id}.csv", ["Rank", "Crop", "Confidence", "Suitability"], rows)
        return build_pdf_response(
            f"crop_rec_{rec.id}.pdf",
            f"ML Crop Recommendation Report — Top: {rec.top_crop}",
            f"Model: {rec.model_name} ({rec.model_version}) | Input N={rec.input_params.get('N')}, P={rec.input_params.get('P')}, K={rec.input_params.get('K')}, pH={rec.input_params.get('ph')}",
            ["Rank", "Recommended Crop", "Model Confidence", "Suitability"],
            rows,
            notes=" ".join(rec.limitations) if rec.limitations else "Generated from trained AgriSense Crop Recommendation model.",
        )


class YieldPredictionViewSet(viewsets.ModelViewSet):
    serializer_class = YieldPredictionSerializer
    permission_classes = [
        require_roles(
            RoleCode.SUPER_ADMIN,
            RoleCode.PLATFORM_ADMIN,
            RoleCode.AGRONOMIST,
            RoleCode.FIELD_OFFICER,
            RoleCode.FARMER,
        )
    ]

    def get_queryset(self):
        user = self.request.user
        qs = YieldPrediction.objects.select_related("user", "farm").all()
        if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST):
            return qs
        if user.has_role(RoleCode.FIELD_OFFICER):
            farmer_ids = FarmAssignment.objects.filter(
                field_officer=user, is_active=True
            ).values_list("farmer__user_id", flat=True)
            return qs.filter(user_id__in=farmer_ids)
        return qs.filter(user=user)

    def create(self, request, *args, **kwargs):
        farm = _validate_farm_access(request.user, request.data.get("farm"))
        required = ["crop", "N", "P", "K", "ph", "rainfall", "temperature", "humidity"]
        missing = [f for f in required if request.data.get(f) in (None, "")]
        if missing:
            raise ValidationError(f"Missing required yield prediction parameters: {missing}")

        t0 = time.perf_counter()
        result = predict_yield(request.data)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        yp = YieldPrediction.objects.create(
            user=request.user,
            farm=farm,
            crop_name=result["crop"],
            season=request.data.get("season", "Kharif"),
            area_ha=result["area_ha"],
            input_params={
                k: request.data.get(k)
                for k in ["state", "crop", "season", "soil_type", "N", "P", "K", "ph", "rainfall", "temperature", "humidity", "irrigation_available", "area_ha"]
            },
            predicted_yield_t_per_ha=result["predicted_yield_t_per_ha"],
            estimated_total_tonnes=result["estimated_total_production_tonnes"],
            confidence_interval=result["confidence_interval_90_t_per_ha"],
            historical_regional_yield=result["historical_regional_yield_t_per_ha"],
            influencing_factors=result["influencing_factors"],
            limitations=result["limitations"],
            model_name=result["model_name"],
            model_version=result["model_version"],
        )
        mv = ModelVersion.objects.filter(ml_model__task_type="YIELD_PREDICTION", status="APPROVED_DEPLOYED").first()
        PredictionLog.objects.create(
            model_version=mv,
            user=request.user,
            task_type="YIELD_PREDICTION",
            latency_ms=latency_ms,
            input_summary={"crop": yp.crop_name, "yield_t_ha": yp.predicted_yield_t_per_ha},
        )
        log_audit_event(
            request,
            action="YIELD_PREDICTION_GENERATED",
            resource_type="YieldPrediction",
            resource_id=str(yp.id),
            details={"crop": yp.crop_name, "yield_t_ha": yp.predicted_yield_t_per_ha},
        )
        payload = YieldPredictionSerializer(yp).data
        payload["disclaimer"] = result["disclaimer"]
        return Response(payload, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def export_report(self, request, pk=None):
        yp = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        rows = [
            ["Crop & Season", f"{yp.crop_name} ({yp.season})"],
            ["Farm Area", f"{yp.area_ha} ha"],
            ["Predicted Yield (Estimate)", f"{yp.predicted_yield_t_per_ha} tonnes/ha"],
            ["90% Uncertainty Band", f"{yp.confidence_interval[0]} - {yp.confidence_interval[1]} tonnes/ha" if len(yp.confidence_interval) == 2 else "N/A"],
            ["Estimated Total Production", f"{yp.estimated_total_tonnes} tonnes"],
            ["Historical Regional Reference", f"{yp.historical_regional_yield} tonnes/ha"],
            ["ML Model", f"{yp.model_name} ({yp.model_version})"],
        ]
        if fmt == "csv":
            return build_csv_response(f"yield_pred_{yp.id}.csv", ["Metric", "Estimate"], rows)
        return build_pdf_response(
            f"yield_pred_{yp.id}.pdf",
            f"Crop Yield Prediction Estimate — {yp.crop_name}",
            "Note: Statistical ML estimate only — not a guaranteed harvest outcome.",
            ["Metric", "Value"],
            rows,
        )


class DiseaseDetectionViewSet(viewsets.ModelViewSet):
    serializer_class = DiseaseDetectionSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [
        require_roles(
            RoleCode.SUPER_ADMIN,
            RoleCode.PLATFORM_ADMIN,
            RoleCode.AGRONOMIST,
            RoleCode.FIELD_OFFICER,
            RoleCode.FARMER,
        )
    ]

    def get_queryset(self):
        user = self.request.user
        qs = DiseaseDetection.objects.select_related("user", "farm").all()
        if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST):
            return qs
        if user.has_role(RoleCode.FIELD_OFFICER):
            farmer_ids = FarmAssignment.objects.filter(
                field_officer=user, is_active=True
            ).values_list("farmer__user_id", flat=True)
            return qs.filter(user_id__in=farmer_ids)
        return qs.filter(user=user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        farm = _validate_farm_access(request.user, request.data.get("farm"))

        instance = serializer.save(
            user=request.user,
            farm=farm,
            detected_crop="Pending",
            possible_condition="Pending",
            confidence_percent=0.0,
            model_name="Pending",
            model_version="v1.0.0",
        )

        t0 = time.perf_counter()
        result = predict_disease(Path(instance.leaf_image.path))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        instance.detected_crop = result["detected_crop"]
        instance.possible_condition = result["possible_condition"]
        instance.is_healthy = result["is_healthy"]
        instance.confidence_percent = result["confidence_percent"]
        instance.top_predictions = result["top_predictions"]
        instance.image_quality = result["image_quality"]
        instance.uncertainty_warning = result["uncertainty_warning"]
        instance.review_requested = result["requires_expert_review"]
        instance.model_name = result["model_name"]
        instance.model_version = result["model_version"]
        instance.save()

        mv = ModelVersion.objects.filter(ml_model__task_type="DISEASE_DETECTION", status="APPROVED_DEPLOYED").first()
        PredictionLog.objects.create(
            model_version=mv,
            user=request.user,
            task_type="DISEASE_DETECTION",
            latency_ms=latency_ms,
            confidence_score=result["confidence_percent"],
            input_summary={"crop": instance.detected_crop, "condition": instance.possible_condition},
        )
        log_audit_event(
            request,
            action="DISEASE_DETECTION_RUN",
            resource_type="DiseaseDetection",
            resource_id=str(instance.id),
            details={"condition": instance.possible_condition, "confidence": instance.confidence_percent},
        )
        data = DiseaseDetectionSerializer(instance, context={"request": request}).data
        data["disclaimer"] = result["disclaimer"]
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def request_review(self, request, pk=None):
        det = self.get_object()
        det.review_requested = True
        det.save(update_fields=["review_requested"])
        return Response(DiseaseDetectionSerializer(det, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.AGRONOMIST)])
    def agronomist_review(self, request, pk=None):
        det = self.get_object()
        det.agronomist_reviewed = True
        det.reviewed_by = request.user
        det.agronomist_notes = request.data.get("agronomist_notes", "")
        if request.data.get("confirmed_condition"):
            det.possible_condition = request.data["confirmed_condition"]
        det.save()
        Notification.objects.create(
            recipient=det.user,
            title=f"Agronomist Review: {det.detected_crop}",
            message=f"Agronomist {request.user.full_name} reviewed your leaf scan: {det.agronomist_notes or det.possible_condition}",
            category="DISEASE_UPDATE",
            link="/app/disease-detection",
        )
        return Response(DiseaseDetectionSerializer(det, context={"request": request}).data)

    @action(detail=True, methods=["get"])
    def export_report(self, request, pk=None):
        det = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        rows = [
            ["Detected Crop", det.detected_crop],
            ["Possible Condition", det.possible_condition],
            ["Confidence", f"{det.confidence_percent}%"],
            ["Healthy Leaf", "Yes" if det.is_healthy else "No"],
            ["Agronomist Reviewed", "Yes" if det.agronomist_reviewed else "Pending"],
            ["Agronomist Notes", det.agronomist_notes or "Not reviewed yet"],
        ]
        if fmt == "csv":
            return build_csv_response(f"disease_scan_{det.id}.csv", ["Field", "Result"], rows)
        return build_pdf_response(
            f"disease_scan_{det.id}.pdf",
            f"Plant Leaf Disease Screening — {det.detected_crop}",
            "Disclaimer: Automated computer-vision screening only; consult a certified agronomist before chemical spraying.",
            ["Attribute", "Screening Output"],
            rows,
            notes=det.uncertainty_warning or "Standard screening confidence.",
        )


class DiseaseKnowledgeViewSet(viewsets.ModelViewSet):
    queryset = DiseaseKnowledge.objects.all()
    serializer_class = DiseaseKnowledgeSerializer

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [require_roles(RoleCode.SUPER_ADMIN, RoleCode.AGRONOMIST)()]


class MarketViewSet(viewsets.ModelViewSet):
    queryset = Market.objects.all()
    serializer_class = MarketSerializer
    filterset_fields = ["state", "district"]
    search_fields = ["name", "district", "state"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [require_roles(RoleCode.SUPER_ADMIN, RoleCode.MARKET_ANALYST)()]


class CommodityPriceViewSet(viewsets.ModelViewSet):
    queryset = CommodityPrice.objects.select_related("market").all()
    serializer_class = CommodityPriceSerializer
    filterset_fields = ["commodity", "market", "market__state", "market__district", "price_type", "price_date"]
    search_fields = ["commodity", "market__name", "market__district", "market__state"]

    def get_permissions(self):
        if self.action in {"list", "retrieve", "latest_highlights", "trend", "forecast", "export_comparison"}:
            return [AllowAny()]
        return [require_roles(RoleCode.SUPER_ADMIN, RoleCode.MARKET_ANALYST)()]

    def perform_create(self, serializer):
        obj = serializer.save(recorded_by=self.request.user)
        log_audit_event(
            self.request,
            action="MANDI_PRICE_RECORDED",
            resource_type="CommodityPrice",
            resource_id=str(obj.id),
            details={"commodity": obj.commodity, "modal_inr": str(obj.modal_price_inr)},
        )

    @action(detail=False, methods=["get"])
    def latest_highlights(self, request):
        """Return latest reported prices per market+commodity for homepage & market cards."""
        latest_date = CommodityPrice.objects.aggregate(max_d=Max("price_date"))["max_d"]
        qs = CommodityPrice.objects.select_related("market")
        if latest_date:
            qs = qs.filter(price_date=latest_date)
        state = request.query_params.get("state")
        commodity = request.query_params.get("commodity")
        if state:
            qs = qs.filter(market__state__iexact=state)
        if commodity:
            qs = qs.filter(commodity__icontains=commodity)
        return Response({
            "latest_date": latest_date.isoformat() if latest_date else None,
            "data_freshness": "HISTORICAL_REFERENCE_DATASET" if not settings.AGMARKNET_API_KEY else "AGMARKNET_LIVE",
            "results": CommodityPriceSerializer(qs[:30], many=True).data,
        })

    @action(detail=False, methods=["get"])
    def trend(self, request):
        commodity = request.query_params.get("commodity", "Cotton")
        market_id = request.query_params.get("market")
        qs = CommodityPrice.objects.select_related("market").filter(commodity__icontains=commodity)
        if market_id:
            qs = qs.filter(market_id=market_id)
        qs = qs.order_by("price_date")[:120]
        return Response(CommodityPriceSerializer(qs, many=True).data)

    @action(detail=False, methods=["get"])
    def forecast(self, request):
        commodity = request.query_params.get("commodity", "Cotton")
        market_id = request.query_params.get("market")
        horizon = min(30, max(3, int(request.query_params.get("days", 14))))

        qs = CommodityPrice.objects.select_related("market").filter(commodity__icontains=commodity)
        if market_id:
            qs = qs.filter(market_id=market_id)
        else:
            first_price = qs.first()
            if first_price:
                qs = qs.filter(market=first_price.market)

        history = list(qs.order_by("price_date"))
        if len(history) < 14:
            return Response({"detail": "Need at least 14 historical price points to generate a forecast."}, status=400)

        market = history[-1].market
        prices_float = [float(p.modal_price_inr) for p in history]
        forecasts = forecast_series(
            history_prices=prices_float,
            last_date_str=history[-1].price_date.isoformat(),
            commodity=history[-1].commodity,
            state=market.state,
            horizon_days=horizon,
        )
        return Response({
            "market": MarketSerializer(market).data,
            "commodity": history[-1].commodity,
            "historical_actual": [
                {
                    "date": p.price_date.isoformat(),
                    "modal_price_inr": float(p.modal_price_inr),
                    "min_price_inr": float(p.min_price_inr),
                    "max_price_inr": float(p.max_price_inr),
                    "price_type": p.price_type,
                }
                for p in history[-30:]
            ],
            "forecasted_future": forecasts,
            "disclaimer": "Forecasted prices are statistical ML projections — never actual mandi auction quotes.",
        })

    @action(detail=False, methods=["post"], permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.MARKET_ANALYST)])
    def import_csv(self, request):
        csv_file = request.FILES.get("file")
        if not csv_file:
            raise ValidationError("CSV file is required.")
        df = pd.read_csv(csv_file)
        required = {"market_name", "state", "district", "commodity", "price_date", "min_price_inr", "max_price_inr", "modal_price_inr"}
        if not required.issubset(set(df.columns)):
            raise ValidationError(f"CSV must contain columns: {sorted(required)}")
        imported = 0
        for _, row in df.head(500).iterrows():
            mkt, _ = Market.objects.get_or_create(
                name=str(row["market_name"]),
                defaults={"state": str(row["state"]), "district": str(row["district"])},
            )
            CommodityPrice.objects.update_or_create(
                market=mkt,
                commodity=str(row["commodity"]),
                price_date=pd.to_datetime(row["price_date"]).date(),
                variety=str(row.get("variety", "FAQ")),
                defaults={
                    "min_price_inr": float(row["min_price_inr"]),
                    "max_price_inr": float(row["max_price_inr"]),
                    "modal_price_inr": float(row["modal_price_inr"]),
                    "arrivals_tonnes": float(row.get("arrivals_tonnes", 0)),
                    "price_type": "ACTUAL_REPORTED",
                    "data_source": "ANALYST_CSV_IMPORT",
                    "recorded_by": request.user,
                },
            )
            imported += 1
        return Response({"imported_rows": imported}, status=201)

    @action(detail=False, methods=["get"])
    def export_comparison(self, request):
        fmt = request.query_params.get("format", "csv").lower()
        commodity = request.query_params.get("commodity", "")
        qs = CommodityPrice.objects.select_related("market").order_by("-price_date")
        if commodity:
            qs = qs.filter(commodity__icontains=commodity)
        rows = [
            [
                p.price_date.isoformat(),
                p.market.name,
                p.market.state,
                p.commodity,
                f"INR {p.min_price_inr}",
                f"INR {p.modal_price_inr}",
                f"INR {p.max_price_inr}",
                p.price_type,
            ]
            for p in qs[:60]
        ]
        headers = ["Date", "Market", "State", "Commodity", "Min", "Modal", "Max", "Type"]
        if fmt == "pdf":
            return build_pdf_response(
                "mandi_price_comparison.pdf",
                "Mandi Market Price Comparison Report",
                "Distinguishing actual reported mandi prices from estimated series.",
                headers,
                rows,
            )
        return build_csv_response("mandi_price_comparison.csv", headers, rows)


class DatasetViewSet(viewsets.ModelViewSet):
    queryset = Dataset.objects.all()
    serializer_class = DatasetSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.ML_DATA_ADMIN)]

    def create(self, request, *args, **kwargs):
        upload = request.FILES.get("file")
        task_type = request.data.get("task_type", "CROP_RECOMMENDATION")
        name = request.data.get("name") or (upload.name if upload else "Uploaded Dataset")
        if not upload:
            raise ValidationError("Dataset CSV file is required.")
        if not upload.name.lower().endswith(".csv"):
            raise ValidationError("Only .csv tabular datasets are supported for upload.")

        save_dir = DATASETS_DIR / "uploads"
        save_dir.mkdir(parents=True, exist_ok=True)
        dest = save_dir / f"{int(time.time())}_{os.path.basename(upload.name)}"
        with open(dest, "wb") as fh:
            for chunk in upload.chunks():
                fh.write(chunk)

        df = pd.read_csv(dest)
        eda = inspect_dataframe(df)
        ds = Dataset.objects.create(
            name=name,
            task_type=task_type,
            file_path=str(dest),
            row_count=eda["row_count"],
            column_count=eda["column_count"],
            missing_count=eda["total_missing"],
            duplicate_count=eda["duplicate_rows"],
            eda_summary=eda,
            uploaded_by=request.user,
        )
        log_audit_event(
            request,
            action="DATASET_UPLOADED",
            resource_type="Dataset",
            resource_id=str(ds.id),
            details={"name": name, "rows": ds.row_count},
        )
        return Response(DatasetSerializer(ds).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def clean(self, request, pk=None):
        ds = self.get_object()
        df = pd.read_csv(ds.file_path)
        num_cols = df.select_dtypes(include="number").columns.tolist()
        cat_cols = [c for c in df.columns if c not in num_cols]
        cleaned, clog = clean_tabular_dataset(
            df,
            required_columns=list(df.columns),
            numeric_columns=num_cols,
            categorical_columns=cat_cols,
            clip_outliers=True,
        )
        cleaned.to_csv(ds.file_path, index=False)
        eda = inspect_dataframe(cleaned)
        ds.row_count = eda["row_count"]
        ds.missing_count = eda["total_missing"]
        ds.duplicate_count = eda["duplicate_rows"]
        ds.eda_summary = eda
        ds.cleaning_log = clog
        ds.save()
        return Response(DatasetSerializer(ds).data)


class MLModelGovernanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MLModel.objects.prefetch_related("versions").all()
    serializer_class = MLModelSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.ML_DATA_ADMIN)]


class ModelVersionViewSet(viewsets.ModelViewSet):
    queryset = ModelVersion.objects.select_related("ml_model", "trained_by", "approved_by").all()
    serializer_class = ModelVersionSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.ML_DATA_ADMIN)]

    @action(detail=False, methods=["get"])
    def evaluations(self, request):
        return Response(get_evaluation_summary())

    @action(detail=False, methods=["post"])
    def retrain(self, request):
        task = request.data.get("task_type", "CROP_RECOMMENDATION")
        version_tag = request.data.get("version_tag") or f"v1.{int(time.time()) % 10000}.0"
        dataset_id = request.data.get("dataset_id")
        ds_path = None
        if dataset_id:
            ds = Dataset.objects.filter(id=dataset_id).first()
            if ds:
                ds_path = Path(ds.file_path)

        if task == "CROP_RECOMMENDATION":
            ev = train_crop_recommendation(dataset_path=ds_path, version=version_tag)
            ml_name = "CropRecommendationEngine"
        elif task == "YIELD_PREDICTION":
            ev = train_yield_prediction(dataset_path=ds_path, version=version_tag)
            ml_name = "CropYieldRegressor"
        elif task == "DISEASE_DETECTION":
            ev = train_disease_model(version=version_tag)
            ml_name = "PlantDiseaseVisionNet"
        elif task == "PRICE_FORECASTING":
            ev = train_price_forecasting(dataset_path=ds_path, version=version_tag)
            ml_name = "MandiPriceForecaster"
        else:
            raise ValidationError("Unsupported task_type.")

        clear_artifact_cache()
        ml_model, _ = MLModel.objects.get_or_create(
            name=ml_name,
            defaults={"task_type": task, "algorithm": ev["selected_model"]},
        )
        mv = ModelVersion.objects.create(
            ml_model=ml_model,
            version_tag=version_tag,
            artifact_path=ev["artifact_path"],
            status="PENDING_APPROVAL",
            trained_by=request.user,
            metrics_summary=ev["model_comparison"][ev["selected_model"]],
            model_comparison=ev["model_comparison"],
            drift_status="HEALTHY",
        )
        log_audit_event(
            request,
            action="ML_MODEL_RETRAINED",
            resource_type="ModelVersion",
            resource_id=str(mv.id),
            details={"task": task, "version": version_tag, "status": "PENDING_APPROVAL"},
        )
        return Response(ModelVersionSerializer(mv).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def request_deployment(self, request, pk=None):
        mv = self.get_object()
        mv.status = "PENDING_APPROVAL"
        mv.save(update_fields=["status"])
        return Response(ModelVersionSerializer(mv).data)

    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def approve_deployment(self, request, pk=None):
        """Strictly Super Admin only: approve or reject ML model deployment."""
        mv = self.get_object()
        decision = request.data.get("decision", "APPROVE").upper()
        if decision == "REJECT":
            mv.status = "REJECTED"
            mv.approved_by = request.user
            mv.approved_at = timezone.now()
            mv.save()
        else:
            ModelVersion.objects.filter(
                ml_model=mv.ml_model, status="APPROVED_DEPLOYED"
            ).update(status="ARCHIVED")
            mv.status = "APPROVED_DEPLOYED"
            mv.approved_by = request.user
            mv.approved_at = timezone.now()
            mv.save()
        log_audit_event(
            request,
            action=f"ML_DEPLOYMENT_{decision}",
            resource_type="ModelVersion",
            resource_id=str(mv.id),
            details={"model": mv.ml_model.name, "version": mv.version_tag},
        )
        return Response(ModelVersionSerializer(mv).data)

    @action(detail=True, methods=["get"], permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.ML_DATA_ADMIN)])
    def export_evaluation(self, request, pk=None):
        mv = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        rows = [[k, str(v)] for k, v in mv.metrics_summary.items() if k != "confusion_matrix"]
        if fmt == "csv":
            return build_csv_response(f"model_eval_{mv.id}.csv", ["Metric", "Value"], rows)
        return build_pdf_response(
            f"model_eval_{mv.id}.pdf",
            f"ML Model Evaluation — {mv.ml_model.name} ({mv.version_tag})",
            f"Status: {mv.status} | Drift: {mv.drift_status}",
            ["Evaluation Metric", "Measured Result"],
            rows,
        )


class PredictionLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PredictionLog.objects.select_related("user", "model_version__ml_model").all()
    serializer_class = PredictionLogSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.ML_DATA_ADMIN)]


class DashboardOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        role = user.primary_role
        payload = {"role": role, "user_name": user.full_name}

        if role == RoleCode.SUPER_ADMIN:
            role_dist = list(
                User.objects.values("user_roles__role__code").annotate(count=Count("id")).order_by("-count")
            )
            region_dist = list(FarmerProfile.objects.values("state").annotate(count=Count("id")).order_by("-count"))
            payload["metrics"] = {
                "total_users": User.objects.count(),
                "active_farmers": FarmerProfile.objects.filter(user__is_active=True).count(),
                "total_farms": Farm.objects.count(),
                "total_predictions": (
                    CropRecommendation.objects.count()
                    + YieldPrediction.objects.count()
                    + DiseaseDetection.objects.count()
                ),
                "pending_model_approvals": ModelVersion.objects.filter(status="PENDING_APPROVAL").count(),
                "open_tickets": SupportTicket.objects.exclude(status="CLOSED").count(),
                "datasets_count": Dataset.objects.count(),
                "weather_api_mode": "LIVE" if settings.WEATHER_API_KEY else "DEMO_MODE",
            }
            payload["role_distribution"] = role_dist
            payload["regional_distribution"] = region_dist
            payload["recent_audit_logs"] = list(
                AuditLog.objects.values("id", "actor_email", "actor_role", "action", "resource_type", "status", "created_at")[:8]
            )
            payload["pending_models"] = ModelVersionSerializer(
                ModelVersion.objects.filter(status="PENDING_APPROVAL"), many=True
            ).data

        elif role == RoleCode.PLATFORM_ADMIN:
            payload["metrics"] = {
                "total_farmers": FarmerProfile.objects.count(),
                "pending_verifications": FarmerProfile.objects.filter(verification_status="PENDING").count(),
                "active_accounts": User.objects.filter(is_active=True).exclude(user_roles__role__code=RoleCode.SUPER_ADMIN).count(),
                "inactive_accounts": User.objects.filter(is_active=False).count(),
                "field_officers": User.objects.filter(user_roles__role__code=RoleCode.FIELD_OFFICER).count(),
                "agronomists": User.objects.filter(user_roles__role__code=RoleCode.AGRONOMIST).count(),
                "open_tickets": SupportTicket.objects.filter(status__in=["OPEN", "IN_PROGRESS"]).count(),
            }

        elif role == RoleCode.ML_DATA_ADMIN:
            payload["metrics"] = {
                "datasets": Dataset.objects.count(),
                "model_versions": ModelVersion.objects.count(),
                "deployed_models": ModelVersion.objects.filter(status="APPROVED_DEPLOYED").count(),
                "pending_approvals": ModelVersion.objects.filter(status="PENDING_APPROVAL").count(),
                "prediction_logs": PredictionLog.objects.count(),
                "avg_latency_ms": round(float(PredictionLog.objects.aggregate(avg=Avg("latency_ms"))["avg"] or 0.0), 2),
            }
            payload["evaluations"] = get_evaluation_summary()

        elif role == RoleCode.AGRONOMIST:
            payload["metrics"] = {
                "pending_crop_reviews": CropRecommendation.objects.filter(agronomist_validated=False).count(),
                "disease_cases_to_review": DiseaseDetection.objects.filter(review_requested=True, agronomist_reviewed=False).count(),
                "irrigation_reviews": IrrigationRecommendation.objects.filter(agronomist_reviewed=False).count(),
                "published_advisories": Advisory.objects.filter(is_published=True).count(),
            }

        elif role == RoleCode.FIELD_OFFICER:
            assigned = FarmAssignment.objects.filter(field_officer=user, is_active=True)
            farmer_ids = assigned.values_list("farmer_id", flat=True)
            payload["metrics"] = {
                "assigned_farmers": farmer_ids.distinct().count(),
                "assigned_farms": Farm.objects.filter(farmer_id__in=farmer_ids).count(),
                "pending_farm_verifications": Farm.objects.filter(farmer_id__in=farmer_ids, verification_status="PENDING").count(),
                "soil_records_count": SoilRecord.objects.filter(farm__farmer_id__in=farmer_ids).count(),
                "inspections_submitted": FieldInspection.objects.filter(field_officer=user).count(),
            }

        elif role == RoleCode.MARKET_ANALYST:
            payload["metrics"] = {
                "total_markets": Market.objects.count(),
                "price_records": CommodityPrice.objects.count(),
                "commodities_tracked": CommodityPrice.objects.values("commodity").distinct().count(),
                "latest_price_date": str(CommodityPrice.objects.aggregate(m=Max("price_date"))["m"] or ""),
            }

        else:  # FARMER
            profile = FarmerProfile.objects.filter(user=user).first()
            farms = Farm.objects.filter(farmer=profile) if profile else Farm.objects.none()
            payload["metrics"] = {
                "my_farms": farms.count(),
                "soil_records": SoilRecord.objects.filter(farm__in=farms).count(),
                "crop_recommendations": CropRecommendation.objects.filter(user=user).count(),
                "yield_predictions": YieldPrediction.objects.filter(user=user).count(),
                "disease_scans": DiseaseDetection.objects.filter(user=user).count(),
                "irrigation_plans": IrrigationRecommendation.objects.filter(farm__in=farms).count(),
                "unread_notifications": Notification.objects.filter(recipient=user, is_read=False).count(),
                "verification_status": profile.verification_status if profile else "PENDING",
            }
            payload["recent_recommendations"] = CropRecommendationSerializer(
                CropRecommendation.objects.filter(user=user)[:3], many=True
            ).data

        return Response(payload)


class AnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        state = request.query_params.get("state")
        crop = request.query_params.get("crop")
        season = request.query_params.get("season")

        rec_qs = CropRecommendation.objects.all()
        if request.user.has_role(RoleCode.FARMER):
            rec_qs = rec_qs.filter(user=request.user)
        if crop:
            rec_qs = rec_qs.filter(top_crop__icontains=crop)
        crop_dist = list(rec_qs.values("top_crop").annotate(count=Count("id")).order_by("-count")[:10])

        dis_qs = DiseaseDetection.objects.all()
        if request.user.has_role(RoleCode.FARMER):
            dis_qs = dis_qs.filter(user=request.user)
        disease_dist = list(dis_qs.values("possible_condition").annotate(count=Count("id")).order_by("-count")[:8])

        mkt_qs = CommodityPrice.objects.select_related("market")
        if state:
            mkt_qs = mkt_qs.filter(market__state__icontains=state)
        if crop:
            mkt_qs = mkt_qs.filter(commodity__icontains=crop)
        market_summary = list(
            mkt_qs.values("commodity")
            .annotate(avg_modal=Avg("modal_price_inr"), min_p=Min("min_price_inr"), max_p=Max("max_price_inr"))
            .order_by("-avg_modal")[:10]
        )

        yp_qs = YieldPrediction.objects.all()
        if request.user.has_role(RoleCode.FARMER):
            yp_qs = yp_qs.filter(user=request.user)
        if season:
            yp_qs = yp_qs.filter(season__iexact=season)
        yield_vs_hist = [
            {
                "crop": y.crop_name,
                "predicted_t_ha": y.predicted_yield_t_per_ha,
                "historical_t_ha": y.historical_regional_yield or 0,
            }
            for y in yp_qs[:12]
        ]

        return Response({
            "crop_recommendation_distribution": crop_dist,
            "disease_statistics": disease_dist,
            "market_summary": market_summary,
            "yield_comparison": yield_vs_hist,
        })
