"""
REST API Views for Farmer/Farm Management, Field Assignments, Soil Analysis,
Weather Intelligence, Crop Catalog, Smart Irrigation, Field Inspections, and Farming Plans.
"""

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from agriculture.irrigation_engine import compute_irrigation_advice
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
)
from agriculture.serializers import (
    CropSeasonSerializer,
    CropSerializer,
    FarmAssignmentSerializer,
    FarmerProfileSerializer,
    FarmingPlanSerializer,
    FarmSerializer,
    FieldInspectionSerializer,
    IrrigationRecommendationSerializer,
    SoilRecordSerializer,
)
from agriculture.weather_service import DISTRICT_CLIMATE_REF, fetch_weather_for_location
from core.audit import log_audit_event
from core.models import Notification, Role, RoleCode, User, UserRole
from core.permissions import IsFarmerOwnerOrAuthorizedStaff, require_roles
from core.reports import build_csv_response, build_pdf_response


def _assess_soil_health(record_data: dict) -> dict:
    n = float(record_data["nitrogen"])
    p = float(record_data["phosphorus"])
    k = float(record_data["potassium"])
    ph = float(record_data["ph"])

    def band(val, low, high):
        if val < low:
            return "LOW"
        if val > high:
            return "HIGH"
        return "OPTIMAL"

    ph_status = "ACIDIC" if ph < 5.8 else ("ALKALINE" if ph > 7.8 else "NEUTRAL_OPTIMAL")
    n_s, p_s, k_s = band(n, 45, 130), band(p, 25, 80), band(k, 25, 90)
    score = 100
    for s in (n_s, p_s, k_s):
        if s == "LOW":
            score -= 18
        elif s == "HIGH":
            score -= 8
    if ph_status != "NEUTRAL_OPTIMAL":
        score -= 15

    recommendations = []
    if n_s == "LOW":
        recommendations.append("Nitrogen deficit: consider basal green manuring or split urea/neem-coated nitrogen.")
    if p_s == "LOW":
        recommendations.append("Phosphorus deficit: apply DAP or rock phosphate based on crop stage.")
    if k_s == "LOW":
        recommendations.append("Potassium deficit: supplement with MOP (Muriate of Potash) to strengthen stem/grain fill.")
    if ph_status == "ACIDIC":
        recommendations.append("Soil is acidic (pH < 5.8): agricultural lime application may improve nutrient availability.")
    elif ph_status == "ALKALINE":
        recommendations.append("Soil is alkaline (pH > 7.8): gypsum and organic compost help buffer pH.")
    if not recommendations:
        recommendations.append("NPK and soil pH fall within balanced agronomic ranges for most regional crops.")

    return {
        "health_score": max(20, score),
        "nitrogen_status": n_s,
        "phosphorus_status": p_s,
        "potassium_status": k_s,
        "ph_status": ph_status,
        "measurement_note": "Laboratory tested" if record_data.get("measurement_source") == "LABORATORY" else "Field estimated — lab soil card recommended before bulk fertilizer purchase.",
        "recommendations": recommendations,
    }


def _get_accessible_farms(user: User):
    if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST):
        return Farm.objects.select_related("farmer__user").all()
    if user.has_role(RoleCode.FIELD_OFFICER):
        assigned_farmer_ids = FarmAssignment.objects.filter(
            field_officer=user, is_active=True
        ).values_list("farmer_id", flat=True)
        return Farm.objects.select_related("farmer__user").filter(farmer_id__in=assigned_farmer_ids)
    if user.has_role(RoleCode.FARMER):
        return Farm.objects.select_related("farmer__user").filter(farmer__user=user)
    return Farm.objects.none()


class FarmerProfileViewSet(viewsets.ModelViewSet):
    serializer_class = FarmerProfileSerializer
    permission_classes = [
        require_roles(
            RoleCode.SUPER_ADMIN,
            RoleCode.PLATFORM_ADMIN,
            RoleCode.FIELD_OFFICER,
            RoleCode.AGRONOMIST,
            RoleCode.FARMER,
        )
    ]
    filterset_fields = ["state", "district", "verification_status"]
    search_fields = ["user__full_name", "user__email", "village", "mandal", "district"]

    def get_queryset(self):
        user = self.request.user
        qs = FarmerProfile.objects.select_related("user").all()
        if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.AGRONOMIST):
            return qs
        if user.has_role(RoleCode.FIELD_OFFICER):
            assigned_ids = FarmAssignment.objects.filter(
                field_officer=user, is_active=True
            ).values_list("farmer_id", flat=True)
            return qs.filter(id__in=assigned_ids)
        return qs.filter(user=user)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.FIELD_OFFICER)],
    )
    @transaction.atomic
    def register_farmer(self, request):
        """Allow Field Officers or Admins to register a new Farmer and auto-assign to Field Officer."""
        email = str(request.data.get("email", "")).lower().strip()
        full_name = str(request.data.get("full_name", "")).strip()
        password = str(request.data.get("password") or "Farmer@2026!")
        if not email or not full_name:
            raise ValidationError("email and full_name are required.")
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")

        user = User.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
            mobile_number=request.data.get("mobile_number", ""),
            preferred_language=request.data.get("preferred_language", "en"),
            state=request.data.get("state", "Telangana"),
            district=request.data.get("district", "Warangal"),
            is_active=True,
            is_verified=False,
        )
        role_obj, _ = Role.objects.get_or_create(code=RoleCode.FARMER, defaults={"name": "Farmer", "hierarchy_level": 70})
        UserRole.objects.create(user=user, role=role_obj, assigned_by=request.user)

        profile = FarmerProfile.objects.create(
            user=user,
            state=request.data.get("state", "Telangana"),
            district=request.data.get("district", "Warangal"),
            mandal=request.data.get("mandal", ""),
            village=request.data.get("village", ""),
            verification_status="PENDING",
        )
        if request.user.has_role(RoleCode.FIELD_OFFICER):
            FarmAssignment.objects.create(
                field_officer=request.user,
                farmer=profile,
                assigned_district=profile.district,
                assigned_village=profile.village,
            )
        log_audit_event(
            request,
            action="FARMER_REGISTERED_BY_STAFF",
            resource_type="FarmerProfile",
            resource_id=str(profile.id),
            details={"farmer_email": email},
        )
        return Response(FarmerProfileSerializer(profile).data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.FIELD_OFFICER)],
    )
    def verify(self, request, pk=None):
        profile = self.get_object()
        status_val = request.data.get("verification_status", "VERIFIED")
        if status_val not in {"VERIFIED", "REJECTED", "PENDING"}:
            raise ValidationError("Invalid verification_status.")
        profile.verification_status = status_val
        profile.verified_by = request.user
        profile.verified_at = timezone.now()
        profile.save()
        if status_val == "VERIFIED":
            profile.user.is_verified = True
            profile.user.save(update_fields=["is_verified"])
        Notification.objects.create(
            recipient=profile.user,
            title="Farmer Profile Verification Update",
            message=f"Your farmer profile verification status is now: {status_val}.",
            category="ACCOUNT_VERIFICATION",
        )
        log_audit_event(
            request,
            action="FARMER_VERIFIED",
            resource_type="FarmerProfile",
            resource_id=str(profile.id),
            details={"status": status_val},
        )
        return Response(FarmerProfileSerializer(profile).data)


class FarmViewSet(viewsets.ModelViewSet):
    serializer_class = FarmSerializer
    permission_classes = [
        require_roles(
            RoleCode.SUPER_ADMIN,
            RoleCode.PLATFORM_ADMIN,
            RoleCode.FIELD_OFFICER,
            RoleCode.AGRONOMIST,
            RoleCode.FARMER,
        ),
        IsFarmerOwnerOrAuthorizedStaff,
    ]
    filterset_fields = ["soil_type", "irrigation_type", "cultivation_status", "verification_status"]
    search_fields = ["farm_name", "current_crop", "farmer__user__full_name", "farmer__district"]

    def get_queryset(self):
        return _get_accessible_farms(self.request.user)

    def perform_create(self, serializer):
        user = self.request.user
        if user.has_role(RoleCode.FARMER):
            profile, _ = FarmerProfile.objects.get_or_create(
                user=user, defaults={"state": user.state or "Telangana", "district": user.district or "Warangal"}
            )
            farm = serializer.save(farmer=profile)
        else:
            farmer_id = self.request.data.get("farmer")
            if not farmer_id:
                raise ValidationError("farmer ID is required when staff creates a farm.")
            profile = FarmerProfile.objects.filter(id=farmer_id).first()
            if not profile:
                raise ValidationError("Invalid farmer ID.")
            if user.has_role(RoleCode.FIELD_OFFICER):
                is_assigned = FarmAssignment.objects.filter(
                    field_officer=user, farmer=profile, is_active=True
                ).exists()
                if not is_assigned:
                    raise PermissionDenied("You can only create farms for farmers assigned to you.")
            farm = serializer.save(farmer=profile)
        log_audit_event(self.request, action="FARM_CREATED", resource_type="Farm", resource_id=str(farm.id))

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.FIELD_OFFICER)],
    )
    def verify_farm(self, request, pk=None):
        farm = self.get_object()
        new_status = request.data.get("verification_status", "VERIFIED")
        if new_status not in {"VERIFIED", "FLAGGED", "PENDING"}:
            raise ValidationError("Invalid verification_status.")
        farm.verification_status = new_status
        farm.verified_by = request.user
        farm.save(update_fields=["verification_status", "verified_by"])
        Notification.objects.create(
            recipient=farm.farmer.user,
            title=f"Farm Verification: {farm.farm_name}",
            message=f"Farm '{farm.farm_name}' has been marked {new_status} by {request.user.full_name}.",
            category="ACCOUNT_VERIFICATION",
            link="/app/farms",
        )
        log_audit_event(
            request,
            action="FARM_VERIFIED",
            resource_type="Farm",
            resource_id=str(farm.id),
            details={"verification_status": new_status},
        )
        return Response(FarmSerializer(farm).data)

    @action(detail=True, methods=["get"])
    def export_report(self, request, pk=None):
        farm = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        soil = farm.soil_records.first()
        rows = [
            ["Farm Name", farm.farm_name],
            ["Farmer", farm.farmer.user.full_name],
            ["Location", f"{farm.farmer.village}, {farm.farmer.mandal}, {farm.farmer.district}, {farm.farmer.state}"],
            ["Area", f"{farm.farm_area} {farm.area_unit} ({farm.area_ha} ha)"],
            ["Soil & Irrigation", f"{farm.soil_type} / {farm.irrigation_type} ({farm.water_availability})"],
            ["Cultivation Status", f"{farm.cultivation_status} ({farm.current_crop or 'N/A'})"],
            ["Verification", farm.verification_status],
        ]
        if soil:
            rows.append(["Latest Soil NPK/pH", f"N={soil.nitrogen}, P={soil.phosphorus}, K={soil.potassium}, pH={soil.ph} ({soil.measurement_source})"])
        if fmt == "csv":
            return build_csv_response(f"farm_{farm.id}_profile.csv", ["Field", "Value"], rows)
        return build_pdf_response(
            f"farm_{farm.id}_profile.pdf",
            f"Farm Profile Report — {farm.farm_name}",
            f"Owner: {farm.farmer.user.full_name} | District: {farm.farmer.district}, {farm.farmer.state}",
            ["Attribute", "Details"],
            rows,
        )


class FarmAssignmentViewSet(viewsets.ModelViewSet):
    queryset = FarmAssignment.objects.select_related("field_officer", "farmer__user", "farm").all()
    serializer_class = FarmAssignmentSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN)]


class SoilRecordViewSet(viewsets.ModelViewSet):
    serializer_class = SoilRecordSerializer
    permission_classes = [
        require_roles(
            RoleCode.SUPER_ADMIN,
            RoleCode.PLATFORM_ADMIN,
            RoleCode.FIELD_OFFICER,
            RoleCode.AGRONOMIST,
            RoleCode.FARMER,
        )
    ]
    filterset_fields = ["farm", "measurement_source", "soil_type"]

    def get_queryset(self):
        farms = _get_accessible_farms(self.request.user)
        return SoilRecord.objects.select_related("farm__farmer__user", "recorded_by").filter(farm__in=farms)

    def perform_create(self, serializer):
        farm = serializer.validated_data["farm"]
        if not _get_accessible_farms(self.request.user).filter(id=farm.id).exists():
            raise PermissionDenied("You do not have permission to record soil data for this farm.")
        summary = _assess_soil_health(serializer.validated_data)
        rec = serializer.save(recorded_by=self.request.user, suitability_summary=summary)
        log_audit_event(
            self.request,
            action="SOIL_RECORD_CREATED",
            resource_type="SoilRecord",
            resource_id=str(rec.id),
            details={"farm_id": farm.id, "source": rec.measurement_source},
        )

    @action(detail=True, methods=["get"])
    def export_report(self, request, pk=None):
        rec = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        rows = [
            ["Farm", rec.farm.farm_name],
            ["Measurement Source", rec.measurement_source],
            ["Nitrogen (N)", f"{rec.nitrogen} kg/ha"],
            ["Phosphorus (P)", f"{rec.phosphorus} kg/ha"],
            ["Potassium (K)", f"{rec.potassium} kg/ha"],
            ["Soil pH", str(rec.ph)],
            ["Electrical Conductivity", f"{rec.electrical_conductivity} dS/m" if rec.electrical_conductivity is not None else "Not measured"],
            ["Organic Carbon", f"{rec.organic_carbon} %" if rec.organic_carbon is not None else "Not measured"],
            ["Soil Moisture", f"{rec.moisture_percent} %" if rec.moisture_percent is not None else "Not measured"],
            ["Health Score", f"{rec.suitability_summary.get('health_score', 'N/A')}/100"],
        ]
        if fmt == "csv":
            return build_csv_response(f"soil_record_{rec.id}.csv", ["Parameter", "Value"], rows)
        return build_pdf_response(
            f"soil_record_{rec.id}.pdf",
            f"Soil Analysis Report — {rec.farm.farm_name}",
            f"Source: {rec.measurement_source} | Recorded: {rec.recorded_at.strftime('%Y-%m-%d')}",
            ["Soil Parameter", "Measured / Reported Value"],
            rows,
            notes="; ".join(rec.suitability_summary.get("recommendations", [])),
        )


class WeatherIntelligenceView(APIView):
    def get_permissions(self):
        return [AllowAny()]

    def get(self, request):
        farm_id = request.query_params.get("farm_id")
        state = request.query_params.get("state", "Telangana")
        district = request.query_params.get("district", "Warangal")
        lat = request.query_params.get("lat")
        lon = request.query_params.get("lon")

        if farm_id and request.user.is_authenticated:
            farm = _get_accessible_farms(request.user).filter(id=farm_id).first()
            if not farm:
                raise PermissionDenied("Cannot access weather for an unauthorized farm.")
            state = farm.farmer.state
            district = farm.farmer.district
            lat = farm.latitude
            lon = farm.longitude

        data = fetch_weather_for_location(
            state=state,
            district=district,
            lat=float(lat) if lat is not None else None,
            lon=float(lon) if lon is not None else None,
        )
        data["available_districts"] = sorted(DISTRICT_CLIMATE_REF.keys())
        return Response(data)


class CropViewSet(viewsets.ModelViewSet):
    queryset = Crop.objects.prefetch_related("seasons").all()
    serializer_class = CropSerializer
    filterset_fields = ["category"]
    search_fields = ["name", "name_te", "botanical_name", "growing_seasons"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [require_roles(RoleCode.SUPER_ADMIN, RoleCode.AGRONOMIST)()]


class CropSeasonViewSet(viewsets.ModelViewSet):
    queryset = CropSeason.objects.select_related("crop").all()
    serializer_class = CropSeasonSerializer
    filterset_fields = ["season_name", "state", "crop"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [require_roles(RoleCode.SUPER_ADMIN, RoleCode.AGRONOMIST)()]


class IrrigationRecommendationViewSet(viewsets.ModelViewSet):
    serializer_class = IrrigationRecommendationSerializer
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
        farms = _get_accessible_farms(self.request.user)
        return IrrigationRecommendation.objects.select_related("farm__farmer__user").filter(farm__in=farms)

    def create(self, request, *args, **kwargs):
        farm_id = request.data.get("farm")
        farm = _get_accessible_farms(request.user).filter(id=farm_id).first()
        if not farm:
            raise PermissionDenied("Invalid or unauthorized farm for irrigation recommendation.")

        try:
            advice = compute_irrigation_advice(request.data)
        except ValueError as exc:
            raise ValidationError(str(exc))

        rec = IrrigationRecommendation.objects.create(
            farm=farm,
            requested_by=request.user,
            crop_name=request.data["crop_name"],
            growth_stage=request.data["growth_stage"],
            soil_moisture_percent=float(request.data["soil_moisture_percent"]),
            soil_type=request.data["soil_type"],
            temperature_c=float(request.data["temperature_c"]),
            humidity_percent=float(request.data["humidity_percent"]),
            rainfall_history_mm=float(request.data.get("rainfall_history_mm") or 0.0),
            forecast_rainfall_mm=float(request.data.get("forecast_rainfall_mm") or 0.0),
            irrigation_method=request.data.get("irrigation_method", farm.irrigation_type),
            water_availability=request.data.get("water_availability", farm.water_availability),
            requirement_level=advice["requirement_level"],
            recommended_timing=advice["recommended_timing"],
            estimated_water_mm=advice["estimated_water_mm"],
            estimated_water_liters_per_ha=advice["estimated_water_liters_per_ha"],
            rainfall_adjustment_note=advice["rainfall_adjustment_note"],
            conservation_tips=advice["conservation_tips"],
        )
        log_audit_event(
            request,
            action="IRRIGATION_RECOMMENDED",
            resource_type="IrrigationRecommendation",
            resource_id=str(rec.id),
            details={"level": rec.requirement_level, "water_mm": rec.estimated_water_mm},
        )
        data = IrrigationRecommendationSerializer(rec).data
        data["diagnostics"] = advice["diagnostics"]
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[require_roles(RoleCode.SUPER_ADMIN, RoleCode.AGRONOMIST)])
    def review(self, request, pk=None):
        rec = self.get_object()
        rec.agronomist_reviewed = True
        rec.reviewed_by = request.user
        rec.review_notes = request.data.get("review_notes", "")
        rec.save()
        return Response(IrrigationRecommendationSerializer(rec).data)

    @action(detail=True, methods=["get"])
    def export_report(self, request, pk=None):
        rec = self.get_object()
        fmt = request.query_params.get("format", "pdf").lower()
        rows = [
            ["Farm", rec.farm.farm_name],
            ["Crop & Growth Stage", f"{rec.crop_name} ({rec.growth_stage})"],
            ["Soil Moisture / Type", f"{rec.soil_moisture_percent}% ({rec.soil_type})"],
            ["Temp / Humidity", f"{rec.temperature_c}°C / {rec.humidity_percent}%"],
            ["Rainfall (Past / Forecast)", f"{rec.rainfall_history_mm} mm / {rec.forecast_rainfall_mm} mm"],
            ["Requirement Level", rec.requirement_level],
            ["Estimated Water Needed", f"{rec.estimated_water_mm} mm ({int(rec.estimated_water_liters_per_ha):,} L/ha)"],
            ["Recommended Timing", rec.recommended_timing],
        ]
        if fmt == "csv":
            return build_csv_response(f"irrigation_{rec.id}.csv", ["Metric", "Value"], rows)
        return build_pdf_response(
            f"irrigation_{rec.id}.pdf",
            f"Smart Irrigation Report — {rec.crop_name}",
            f"Farm: {rec.farm.farm_name} | Method: {rec.irrigation_method}",
            ["Parameter", "Assessment"],
            rows,
            notes=rec.rainfall_adjustment_note,
        )


class FieldInspectionViewSet(viewsets.ModelViewSet):
    serializer_class = FieldInspectionSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN, RoleCode.FIELD_OFFICER)]

    def get_queryset(self):
        user = self.request.user
        if user.has_role(RoleCode.SUPER_ADMIN, RoleCode.PLATFORM_ADMIN):
            return FieldInspection.objects.select_related("farm__farmer__user", "field_officer").all()
        farms = _get_accessible_farms(user)
        return FieldInspection.objects.select_related("farm__farmer__user", "field_officer").filter(
            farm__in=farms, field_officer=user
        )

    def perform_create(self, serializer):
        farm = serializer.validated_data["farm"]
        if not _get_accessible_farms(self.request.user).filter(id=farm.id).exists():
            raise PermissionDenied("You cannot submit field inspections for unassigned farms.")
        obj = serializer.save(field_officer=self.request.user)
        log_audit_event(
            self.request,
            action="FIELD_INSPECTION_SUBMITTED",
            resource_type="FieldInspection",
            resource_id=str(obj.id),
        )


class FarmingPlanViewSet(viewsets.ModelViewSet):
    serializer_class = FarmingPlanSerializer
    permission_classes = [require_roles(RoleCode.SUPER_ADMIN, RoleCode.FARMER)]

    def get_queryset(self):
        user = self.request.user
        if user.has_role(RoleCode.SUPER_ADMIN):
            return FarmingPlan.objects.select_related("farm", "farmer__user").all()
        return FarmingPlan.objects.select_related("farm", "farmer__user").filter(farmer__user=user)

    def perform_create(self, serializer):
        farm = serializer.validated_data["farm"]
        if farm.farmer.user != self.request.user and not self.request.user.has_role(RoleCode.SUPER_ADMIN):
            raise PermissionDenied("You can only save farming plans for your own farms.")
        serializer.save(farmer=farm.farmer)
