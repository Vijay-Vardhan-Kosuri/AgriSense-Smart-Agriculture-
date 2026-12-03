from django.urls import include, path
from rest_framework.routers import DefaultRouter

from agriculture.views import (
    CropSeasonViewSet,
    CropViewSet,
    FarmAssignmentViewSet,
    FarmerProfileViewSet,
    FarmingPlanViewSet,
    FarmViewSet,
    FieldInspectionViewSet,
    IrrigationRecommendationViewSet,
    SoilRecordViewSet,
    WeatherIntelligenceView,
)

router = DefaultRouter()
router.register("farmers", FarmerProfileViewSet, basename="farmers")
router.register("farms", FarmViewSet, basename="farms")
router.register("assignments", FarmAssignmentViewSet, basename="assignments")
router.register("soil-records", SoilRecordViewSet, basename="soil-records")
router.register("crops", CropViewSet, basename="crops")
router.register("crop-seasons", CropSeasonViewSet, basename="crop-seasons")
router.register("irrigation", IrrigationRecommendationViewSet, basename="irrigation")
router.register("inspections", FieldInspectionViewSet, basename="inspections")
router.register("farming-plans", FarmingPlanViewSet, basename="farming-plans")

urlpatterns = [
    path("weather/", WeatherIntelligenceView.as_view(), name="weather-intelligence"),
    path("", include(router.urls)),
]
