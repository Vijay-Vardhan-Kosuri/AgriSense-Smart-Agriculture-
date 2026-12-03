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
