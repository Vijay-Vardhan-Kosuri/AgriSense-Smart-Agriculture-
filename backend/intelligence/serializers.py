"""Serializers for ML Predictions, Disease Detection, Market Intelligence, Datasets & Model Governance."""

import os
from PIL import Image
from django.conf import settings
from rest_framework import serializers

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


class CropRecommendationSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source="user.full_name", read_only=True)
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True, default="")

    class Meta:
        model = CropRecommendation
        fields = "__all__"
        read_only_fields = [
            "id", "user", "top_crop", "confidence_percent", "ranked_crops",
            "contributing_features", "limitations", "model_name", "model_version",
            "agronomist_validated", "flagged_inaccurate", "validated_by", "created_at",
        ]


class YieldPredictionSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source="user.full_name", read_only=True)
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True, default="")

    class Meta:
        model = YieldPrediction
        fields = "__all__"
        read_only_fields = [
            "id", "user", "predicted_yield_t_per_ha", "estimated_total_tonnes",
            "confidence_interval", "influencing_factors", "limitations",
            "model_name", "model_version", "created_at",
        ]


class DiseaseKnowledgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiseaseKnowledge
        fields = "__all__"


class DiseaseDetectionSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source="user.full_name", read_only=True)
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True, default="")
    knowledge = serializers.SerializerMethodField()

    class Meta:
        model = DiseaseDetection
        fields = "__all__"
        read_only_fields = [
            "id", "user", "detected_crop", "possible_condition", "is_healthy",
            "confidence_percent", "top_predictions", "image_quality",
            "uncertainty_warning", "agronomist_reviewed", "reviewed_by",
            "model_name", "model_version", "created_at",
        ]

    def get_knowledge(self, obj):
        key = f"{obj.detected_crop}___{obj.possible_condition.replace(' ', '_')}"
        kb = DiseaseKnowledge.objects.filter(class_key=key).first()
        if kb:
            return DiseaseKnowledgeSerializer(kb).data
        return None

    def validate_leaf_image(self, img_file):
        ext = os.path.splitext(img_file.name)[1].lower()
        if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
            raise serializers.ValidationError(
                f"Unsupported image extension '{ext}'. Allowed: {sorted(settings.ALLOWED_IMAGE_EXTENSIONS)}"
            )
        if img_file.size > settings.MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("Leaf image exceeds 5 MB upload limit.")
        try:
            with Image.open(img_file) as im:
                im.verify()
            img_file.seek(0)
        except Exception:
            raise serializers.ValidationError("Uploaded file is not a valid image.")
        return img_file


class MarketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Market
        fields = "__all__"


class CommodityPriceSerializer(serializers.ModelSerializer):
    market_name = serializers.CharField(source="market.name", read_only=True)
    state = serializers.CharField(source="market.state", read_only=True)
    district = serializers.CharField(source="market.district", read_only=True)

    class Meta:
        model = CommodityPrice
        fields = [
            "id", "market", "market_name", "state", "district",
            "commodity", "variety", "price_date",
            "min_price_inr", "max_price_inr", "modal_price_inr",
            "arrivals_tonnes", "price_type", "data_source", "updated_at",
        ]


class PriceForecastSerializer(serializers.ModelSerializer):
    market_name = serializers.CharField(source="market.name", read_only=True)
    state = serializers.CharField(source="market.state", read_only=True)

    class Meta:
        model = PriceForecast
        fields = "__all__"


class DatasetSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True, default="")

    class Meta:
        model = Dataset
        fields = "__all__"


class ModelEvaluationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelEvaluation
        fields = "__all__"


class ModelVersionSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="ml_model.name", read_only=True)
    task_type = serializers.CharField(source="ml_model.task_type", read_only=True)
    algorithm = serializers.CharField(source="ml_model.algorithm", read_only=True)
    trained_by_name = serializers.CharField(source="trained_by.full_name", read_only=True, default="System Pipeline")
    approved_by_name = serializers.CharField(source="approved_by.full_name", read_only=True, default="")

    class Meta:
        model = ModelVersion
        fields = "__all__"


class MLModelSerializer(serializers.ModelSerializer):
    versions = ModelVersionSerializer(many=True, read_only=True)

    class Meta:
        model = MLModel
        fields = "__all__"


class PredictionLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, default="anonymous")

    class Meta:
        model = PredictionLog
        fields = "__all__"
