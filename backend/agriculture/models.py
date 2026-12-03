"""
Relational models for Farmers, Farms, Field Assignments, Soil Analysis,
Weather Records, Crop Knowledge & Seasons, Irrigation, Field Inspections, and Farming Plans.
"""

from django.conf import settings
from django.db import models


class FarmerProfile(models.Model):
    VERIFICATION_CHOICES = [("PENDING", "Pending"), ("VERIFIED", "Verified"), ("REJECTED", "Rejected")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="farmer_profile")
    state = models.CharField(max_length=80, default="Telangana")
    district = models.CharField(max_length=80, default="Warangal")
    mandal = models.CharField(max_length=80, blank=True)
    village = models.CharField(max_length=80, blank=True)
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_CHOICES, default="PENDING")
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="verified_farmers"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    registration_date = models.DateField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.user.full_name} ({self.district}, {self.state})"


class Farm(models.Model):
    AREA_UNIT_CHOICES = [("ACRES", "Acres"), ("HECTARES", "Hectares"), ("GUNTAS", "Guntas")]
    SOIL_CHOICES = [
        ("Alluvial", "Alluvial"),
        ("Black", "Black Cotton"),
        ("Red", "Red"),
        ("Loamy", "Loamy"),
        ("Clay", "Clay"),
        ("Sandy", "Sandy"),
        ("Laterite", "Laterite"),
    ]
    IRRIGATION_CHOICES = [
        ("Drip", "Drip Irrigation"),
        ("Sprinkler", "Sprinkler"),
        ("Canal", "Canal"),
        ("Borewell", "Borewell"),
        ("Rainfed", "Rainfed"),
    ]
    WATER_CHOICES = [("ABUNDANT", "Abundant"), ("MODERATE", "Moderate"), ("SCARCE", "Scarce")]
    CULTIVATION_CHOICES = [
        ("ACTIVE_CROP", "Active Cultivation"),
        ("FALLOW", "Fallow / Preparing"),
        ("HARVESTED", "Recently Harvested"),
    ]
    VERIFICATION_CHOICES = [("PENDING", "Pending"), ("VERIFIED", "Verified"), ("FLAGGED", "Flagged")]

    farmer = models.ForeignKey(FarmerProfile, on_delete=models.CASCADE, related_name="farms")
    farm_name = models.CharField(max_length=120)
    farm_area = models.DecimalField(max_digits=8, decimal_places=2)
    area_unit = models.CharField(max_length=16, choices=AREA_UNIT_CHOICES, default="ACRES")
    area_ha = models.FloatField(default=1.0)
    soil_type = models.CharField(max_length=32, choices=SOIL_CHOICES, default="Loamy")
    irrigation_type = models.CharField(max_length=32, choices=IRRIGATION_CHOICES, default="Borewell")
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    water_availability = models.CharField(max_length=16, choices=WATER_CHOICES, default="MODERATE")
    cultivation_status = models.CharField(max_length=24, choices=CULTIVATION_CHOICES, default="ACTIVE_CROP")
    current_crop = models.CharField(max_length=80, blank=True)
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_CHOICES, default="PENDING")
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="verified_farms"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        area = float(self.farm_area)
        if self.area_unit == "ACRES":
            self.area_ha = round(area * 0.404686, 4)
        elif self.area_unit == "GUNTAS":
            self.area_ha = round(area * 0.010117, 4)
        else:
            self.area_ha = round(area, 4)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.farm_name} ({self.farmer.user.full_name})"


class FarmAssignment(models.Model):
    field_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assigned_farms"
    )
    farmer = models.ForeignKey(FarmerProfile, on_delete=models.CASCADE, related_name="officer_assignments")
    farm = models.ForeignKey(Farm, null=True, blank=True, on_delete=models.CASCADE, related_name="officer_assignments")
    assigned_district = models.CharField(max_length=80, blank=True)
    assigned_village = models.CharField(max_length=80, blank=True)
    is_active = models.BooleanField(default=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("field_officer", "farmer", "farm")


class SoilRecord(models.Model):
    MEASUREMENT_CHOICES = [("LABORATORY", "Laboratory Measured"), ("ESTIMATED", "Field Estimated")]

    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="soil_records")
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    nitrogen = models.FloatField()
    phosphorus = models.FloatField()
    potassium = models.FloatField()
    ph = models.FloatField()
    electrical_conductivity = models.FloatField(null=True, blank=True)
    organic_carbon = models.FloatField(null=True, blank=True)
    soil_type = models.CharField(max_length=32, default="Loamy")
    moisture_percent = models.FloatField(null=True, blank=True)
    temperature_c = models.FloatField(null=True, blank=True)
    measurement_source = models.CharField(max_length=20, choices=MEASUREMENT_CHOICES, default="ESTIMATED")
    lab_report_file = models.FileField(upload_to="soil_reports/", null=True, blank=True)
    suitability_summary = models.JSONField(default=dict, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at"]


class WeatherRecord(models.Model):
    state = models.CharField(max_length=80, db_index=True)
    district = models.CharField(max_length=80, db_index=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    temp_c = models.FloatField()
    temp_min_c = models.FloatField()
    temp_max_c = models.FloatField()
    rainfall_mm = models.FloatField(default=0.0)
    humidity_percent = models.FloatField()
    wind_speed_kmh = models.FloatField()
    condition = models.CharField(max_length=80)
    forecast_json = models.JSONField(default=list, blank=True)
    rainfall_history_json = models.JSONField(default=list, blank=True)
    alerts_json = models.JSONField(default=list, blank=True)
    source_name = models.CharField(max_length=120)
    is_demo_mode = models.BooleanField(default=True)
    fetched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fetched_at"]


class Crop(models.Model):
    name = models.CharField(max_length=80, unique=True)
    name_te = models.CharField(max_length=100, blank=True)
    botanical_name = models.CharField(max_length=120, blank=True)
    category = models.CharField(max_length=40, default="Cereal")
    growing_seasons = models.CharField(max_length=80, default="Kharif, Rabi")
    duration_days_min = models.PositiveSmallIntegerField(default=90)
    duration_days_max = models.PositiveSmallIntegerField(default=130)
    water_requirement_mm = models.CharField(max_length=60, default="600-900 mm")
    ideal_ph_min = models.FloatField(default=5.8)
    ideal_ph_max = models.FloatField(default=7.5)
    ideal_soil_types = models.CharField(max_length=160, default="Loamy, Alluvial")
    description = models.TextField(blank=True)
    description_te = models.TextField(blank=True)
    guidelines = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class CropSeason(models.Model):
    SEASON_CHOICES = [("Kharif", "Kharif"), ("Rabi", "Rabi"), ("Zaid", "Zaid")]

    crop = models.ForeignKey(Crop, on_delete=models.CASCADE, related_name="seasons")
    season_name = models.CharField(max_length=20, choices=SEASON_CHOICES)
    state = models.CharField(max_length=80, default="All India")
    sowing_months = models.CharField(max_length=60)
    harvesting_months = models.CharField(max_length=60)
    practices = models.TextField(blank=True)

    class Meta:
        unique_together = ("crop", "season_name", "state")


class IrrigationRecommendation(models.Model):
    REQUIREMENT_CHOICES = [("NONE", "No Irrigation Needed"), ("LOW", "Low"), ("MODERATE", "Moderate"), ("HIGH", "High / Urgent")]

    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="irrigation_recommendations")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    crop_name = models.CharField(max_length=80)
    growth_stage = models.CharField(max_length=40)
    soil_moisture_percent = models.FloatField()
    soil_type = models.CharField(max_length=32)
    temperature_c = models.FloatField()
    humidity_percent = models.FloatField()
    rainfall_history_mm = models.FloatField(default=0.0)
    forecast_rainfall_mm = models.FloatField(default=0.0)
    irrigation_method = models.CharField(max_length=32)
    water_availability = models.CharField(max_length=20)
    requirement_level = models.CharField(max_length=20, choices=REQUIREMENT_CHOICES)
    recommended_timing = models.CharField(max_length=120)
    estimated_water_mm = models.FloatField()
    estimated_water_liters_per_ha = models.FloatField()
    rainfall_adjustment_note = models.TextField()
    conservation_tips = models.JSONField(default=list)
    agronomist_reviewed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_irrigations"
    )
    review_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class FieldInspection(models.Model):
    STATUS_CHOICES = [("SUBMITTED", "Submitted"), ("VERIFIED", "Verified"), ("ACTION_REQUIRED", "Action Required")]

    field_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="field_inspections"
    )
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="inspections")
    inspection_date = models.DateField()
    crop_observed = models.CharField(max_length=80, blank=True)
    observations = models.TextField()
    soil_condition_notes = models.CharField(max_length=255, blank=True)
    verification_recommended = models.BooleanField(default=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="SUBMITTED")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-inspection_date", "-created_at"]


class FarmingPlan(models.Model):
    farmer = models.ForeignKey(FarmerProfile, on_delete=models.CASCADE, related_name="farming_plans")
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name="farming_plans")
    title = models.CharField(max_length=160)
    crop_name = models.CharField(max_length=80)
    season = models.CharField(max_length=24)
    target_sowing_date = models.DateField(null=True, blank=True)
    expected_yield_t_per_ha = models.FloatField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
