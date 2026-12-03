"""
Relational models for ML Predictions, Disease Knowledge & Detections,
Mandi Markets & Price Forecasts, Datasets, ML Models, Versions, Evaluations, and Prediction Logs.
"""

from django.conf import settings
from django.db import models

from agriculture.models import Farm


class CropRecommendation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="crop_recommendations")
    farm = models.ForeignKey(Farm, null=True, blank=True, on_delete=models.SET_NULL, related_name="crop_recommendations")
    input_params = models.JSONField(default=dict)
    top_crop = models.CharField(max_length=80)
    confidence_percent = models.FloatField()
    ranked_crops = models.JSONField(default=list)
    contributing_features = models.JSONField(default=list)
    limitations = models.JSONField(default=list)
    model_name = models.CharField(max_length=80)
    model_version = models.CharField(max_length=32)
    agronomist_validated = models.BooleanField(default=False)
    flagged_inaccurate = models.BooleanField(default=False)
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="validated_crop_recs"
    )
    validation_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class YieldPrediction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="yield_predictions")
    farm = models.ForeignKey(Farm, null=True, blank=True, on_delete=models.SET_NULL, related_name="yield_predictions")
    crop_name = models.CharField(max_length=80)
    season = models.CharField(max_length=24, default="Kharif")
    area_ha = models.FloatField(default=1.0)
    input_params = models.JSONField(default=dict)
    predicted_yield_t_per_ha = models.FloatField()
    estimated_total_tonnes = models.FloatField()
    confidence_interval = models.JSONField(default=list)
    historical_regional_yield = models.FloatField(null=True, blank=True)
    actual_yield_t_per_ha = models.FloatField(null=True, blank=True)
    influencing_factors = models.JSONField(default=list)
    limitations = models.JSONField(default=list)
    model_name = models.CharField(max_length=80)
    model_version = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class DiseaseKnowledge(models.Model):
    class_key = models.CharField(max_length=120, unique=True)
    crop_name = models.CharField(max_length=80)
    disease_name = models.CharField(max_length=120)
    is_healthy = models.BooleanField(default=False)
    symptoms = models.TextField()
    management_practices = models.TextField()
    when_to_consult_expert = models.TextField()
    severity_level = models.CharField(max_length=24, default="MODERATE")

    class Meta:
        ordering = ["crop_name", "disease_name"]


class DiseaseDetection(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="disease_detections")
    farm = models.ForeignKey(Farm, null=True, blank=True, on_delete=models.SET_NULL, related_name="disease_detections")
    leaf_image = models.ImageField(upload_to="leaf_uploads/")
    detected_crop = models.CharField(max_length=80)
    possible_condition = models.CharField(max_length=120)
    is_healthy = models.BooleanField(default=False)
    confidence_percent = models.FloatField()
    top_predictions = models.JSONField(default=list)
    image_quality = models.JSONField(default=dict)
    uncertainty_warning = models.TextField(blank=True, null=True)
    review_requested = models.BooleanField(default=False)
    agronomist_reviewed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_diseases"
    )
    agronomist_notes = models.TextField(blank=True)
    model_name = models.CharField(max_length=80)
    model_version = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Market(models.Model):
    name = models.CharField(max_length=140, unique=True)
    state = models.CharField(max_length=80, db_index=True)
    district = models.CharField(max_length=80, db_index=True)
    apmc_code = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["state", "district", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.district}, {self.state})"


class CommodityPrice(models.Model):
    PRICE_TYPE_CHOICES = [
        ("ACTUAL_REPORTED", "Actual Reported Mandi Price"),
        ("ESTIMATED", "Estimated Price"),
    ]

    market = models.ForeignKey(Market, on_delete=models.CASCADE, related_name="prices")
    commodity = models.CharField(max_length=80, db_index=True)
    variety = models.CharField(max_length=60, default="FAQ")
    price_date = models.DateField(db_index=True)
    min_price_inr = models.DecimalField(max_digits=10, decimal_places=2)
    max_price_inr = models.DecimalField(max_digits=10, decimal_places=2)
    modal_price_inr = models.DecimalField(max_digits=10, decimal_places=2)
    arrivals_tonnes = models.FloatField(default=0.0)
    price_type = models.CharField(max_length=24, choices=PRICE_TYPE_CHOICES, default="ACTUAL_REPORTED")
    data_source = models.CharField(max_length=120, default="HISTORICAL_REFERENCE_DATASET")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-price_date", "commodity"]
        unique_together = ("market", "commodity", "price_date", "variety")
        indexes = [models.Index(fields=["commodity", "price_date"])]


class PriceForecast(models.Model):
    market = models.ForeignKey(Market, on_delete=models.CASCADE, related_name="forecasts")
    commodity = models.CharField(max_length=80, db_index=True)
    forecast_date = models.DateField(db_index=True)
    predicted_modal_price_inr = models.DecimalField(max_digits=10, decimal_places=2)
    lower_bound_inr = models.DecimalField(max_digits=10, decimal_places=2)
    upper_bound_inr = models.DecimalField(max_digits=10, decimal_places=2)
    model_version = models.CharField(max_length=32)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["forecast_date"]


class Dataset(models.Model):
    TASK_CHOICES = [
        ("CROP_RECOMMENDATION", "Crop Recommendation"),
        ("YIELD_PREDICTION", "Crop Yield Prediction"),
        ("DISEASE_DETECTION", "Plant Disease Vision"),
        ("PRICE_FORECASTING", "Market Price Forecasting"),
    ]
    name = models.CharField(max_length=140)
    task_type = models.CharField(max_length=32, choices=TASK_CHOICES)
    file_path = models.CharField(max_length=255)
    row_count = models.PositiveIntegerField(default=0)
    column_count = models.PositiveSmallIntegerField(default=0)
    missing_count = models.PositiveIntegerField(default=0)
    duplicate_count = models.PositiveIntegerField(default=0)
    eda_summary = models.JSONField(default=dict)
    cleaning_log = models.JSONField(default=dict)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class MLModel(models.Model):
    name = models.CharField(max_length=120, unique=True)
    task_type = models.CharField(max_length=32)
    algorithm = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ModelVersion(models.Model):
    STATUS_CHOICES = [
        ("TRAINED", "Trained (Staging)"),
        ("PENDING_APPROVAL", "Pending Super Admin Approval"),
        ("APPROVED_DEPLOYED", "Approved & Deployed"),
        ("REJECTED", "Rejected"),
        ("ARCHIVED", "Archived"),
    ]
    ml_model = models.ForeignKey(MLModel, on_delete=models.CASCADE, related_name="versions")
    version_tag = models.CharField(max_length=32)
    artifact_path = models.CharField(max_length=255)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="TRAINED")
    trained_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="trained_models"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_models"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    metrics_summary = models.JSONField(default=dict)
    model_comparison = models.JSONField(default=dict)
    drift_status = models.CharField(max_length=32, default="HEALTHY")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("ml_model", "version_tag")


class ModelEvaluation(models.Model):
    model_version = models.ForeignKey(ModelVersion, on_delete=models.CASCADE, related_name="evaluations")
    dataset = models.ForeignKey(Dataset, null=True, blank=True, on_delete=models.SET_NULL)
    metric_name = models.CharField(max_length=60)
    metric_value = models.FloatField()
    details = models.JSONField(default=dict)
    evaluated_at = models.DateTimeField(auto_now_add=True)


class PredictionLog(models.Model):
    model_version = models.ForeignKey(ModelVersion, null=True, blank=True, on_delete=models.SET_NULL)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    task_type = models.CharField(max_length=32, db_index=True)
    latency_ms = models.FloatField(default=0.0)
    confidence_score = models.FloatField(null=True, blank=True)
    input_summary = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
