"""Serializers for Farmers, Farms, Assignments, Soil Records, Weather, Crops, Irrigation, Inspections, Plans."""

import os
from django.conf import settings
from rest_framework import serializers

from agriculture.models import (
    Crop,
    CropSeason,
    Farm,
    FarmAssignment,
    FarmerProfile,
    FarmingPlan,
    FieldInspection,
    IrrigationRecommendation,
    SoilRecord,
    WeatherRecord,
)


class FarmerProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    mobile_number = serializers.CharField(source="user.mobile_number", read_only=True)
    preferred_language = serializers.CharField(source="user.preferred_language", read_only=True)
    farm_count = serializers.SerializerMethodField()

    class Meta:
        model = FarmerProfile
        fields = [
            "id",
            "user",
            "full_name",
            "email",
            "mobile_number",
            "preferred_language",
            "state",
            "district",
            "mandal",
            "village",
            "verification_status",
            "verified_by",
            "verified_at",
            "registration_date",
            "farm_count",
        ]
        read_only_fields = ["id", "user", "verification_status", "verified_by", "verified_at", "registration_date"]

    def get_farm_count(self, obj):
        return obj.farms.count()


class FarmSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source="farmer.user.full_name", read_only=True)
    farmer_district = serializers.CharField(source="farmer.district", read_only=True)
    farmer_state = serializers.CharField(source="farmer.state", read_only=True)

    class Meta:
        model = Farm
        fields = [
            "id",
            "farmer",
            "farmer_name",
            "farmer_district",
            "farmer_state",
            "farm_name",
            "farm_area",
            "area_unit",
            "area_ha",
            "soil_type",
            "irrigation_type",
            "latitude",
            "longitude",
            "water_availability",
            "cultivation_status",
            "current_crop",
            "verification_status",
            "verified_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "area_ha", "verification_status", "verified_by", "created_at", "updated_at"]
        extra_kwargs = {"farmer": {"required": False}}


class FarmAssignmentSerializer(serializers.ModelSerializer):
    officer_name = serializers.CharField(source="field_officer.full_name", read_only=True)
    farmer_name = serializers.CharField(source="farmer.user.full_name", read_only=True)
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True, default="")

    class Meta:
        model = FarmAssignment
        fields = [
            "id",
            "field_officer",
            "officer_name",
            "farmer",
            "farmer_name",
            "farm",
            "farm_name",
            "assigned_district",
            "assigned_village",
            "is_active",
            "assigned_at",
        ]
        read_only_fields = ["id", "assigned_at"]


class SoilRecordSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True)
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True, default="")

    class Meta:
        model = SoilRecord
        fields = [
            "id",
            "farm",
            "farm_name",
            "recorded_by",
            "recorded_by_name",
            "nitrogen",
            "phosphorus",
            "potassium",
            "ph",
            "electrical_conductivity",
            "organic_carbon",
            "soil_type",
            "moisture_percent",
            "temperature_c",
            "measurement_source",
            "lab_report_file",
            "suitability_summary",
            "recorded_at",
        ]
        read_only_fields = ["id", "recorded_by", "suitability_summary", "recorded_at"]

    def validate_nitrogen(self, val):
        if val < 0 or val > 400:
            raise serializers.ValidationError("Nitrogen must be between 0 and 400 kg/ha.")
        return val

    def validate_phosphorus(self, val):
        if val < 0 or val > 300:
            raise serializers.ValidationError("Phosphorus must be between 0 and 300 kg/ha.")
        return val

    def validate_potassium(self, val):
        if val < 0 or val > 400:
            raise serializers.ValidationError("Potassium must be between 0 and 400 kg/ha.")
        return val

    def validate_ph(self, val):
        if val < 3.0 or val > 10.5:
            raise serializers.ValidationError("Soil pH must be between 3.0 and 10.5.")
        return val

    def validate_lab_report_file(self, f):
        if not f:
            return f
        ext = os.path.splitext(f.name)[1].lower()
        if ext not in settings.ALLOWED_REPORT_EXTENSIONS:
            raise serializers.ValidationError(f"Unsupported report file extension '{ext}'.")
        if f.size > settings.MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("File size exceeds 5 MB limit.")
        return f


class CropSeasonSerializer(serializers.ModelSerializer):
    crop_name = serializers.CharField(source="crop.name", read_only=True)

    class Meta:
        model = CropSeason
        fields = ["id", "crop", "crop_name", "season_name", "state", "sowing_months", "harvesting_months", "practices"]


class CropSerializer(serializers.ModelSerializer):
    seasons = CropSeasonSerializer(many=True, read_only=True)

    class Meta:
        model = Crop
        fields = [
            "id",
            "name",
            "name_te",
            "botanical_name",
            "category",
            "growing_seasons",
            "duration_days_min",
            "duration_days_max",
            "water_requirement_mm",
            "ideal_ph_min",
            "ideal_ph_max",
            "ideal_soil_types",
            "description",
            "description_te",
            "guidelines",
            "seasons",
        ]


class IrrigationRecommendationSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True)

    class Meta:
        model = IrrigationRecommendation
        fields = "__all__"
        read_only_fields = [
            "id",
            "requested_by",
            "requirement_level",
            "recommended_timing",
            "estimated_water_mm",
            "estimated_water_liters_per_ha",
            "rainfall_adjustment_note",
            "conservation_tips",
            "agronomist_reviewed",
            "reviewed_by",
            "created_at",
        ]


class FieldInspectionSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True)
    officer_name = serializers.CharField(source="field_officer.full_name", read_only=True)
    farmer_name = serializers.CharField(source="farm.farmer.user.full_name", read_only=True)

    class Meta:
        model = FieldInspection
        fields = [
            "id",
            "field_officer",
            "officer_name",
            "farm",
            "farm_name",
            "farmer_name",
            "inspection_date",
            "crop_observed",
            "observations",
            "soil_condition_notes",
            "verification_recommended",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "field_officer", "created_at"]


class FarmingPlanSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source="farm.farm_name", read_only=True)

    class Meta:
        model = FarmingPlan
        fields = [
            "id",
            "farmer",
            "farm",
            "farm_name",
            "title",
            "crop_name",
            "season",
            "target_sowing_date",
            "expected_yield_t_per_ha",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "farmer", "created_at"]
