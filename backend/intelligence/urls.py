from django.urls import include, path
from rest_framework.routers import DefaultRouter

from intelligence.views import (
    AnalyticsView,
    CommodityPriceViewSet,
    CropRecommendationViewSet,
    DashboardOverviewView,
    DatasetViewSet,
    DiseaseDetectionViewSet,
    DiseaseKnowledgeViewSet,
    MarketViewSet,
    MLModelGovernanceViewSet,
    ModelVersionViewSet,
    PredictionLogViewSet,
    YieldPredictionViewSet,
)

router = DefaultRouter()
router.register("crop-recommendations", CropRecommendationViewSet, basename="crop-recommendations")
router.register("yield-predictions", YieldPredictionViewSet, basename="yield-predictions")
router.register("disease-detections", DiseaseDetectionViewSet, basename="disease-detections")
router.register("disease-knowledge", DiseaseKnowledgeViewSet, basename="disease-knowledge")
router.register("markets", MarketViewSet, basename="markets")
router.register("market-prices", CommodityPriceViewSet, basename="market-prices")
router.register("datasets", DatasetViewSet, basename="datasets")
router.register("ml-models", MLModelGovernanceViewSet, basename="ml-models")
router.register("model-versions", ModelVersionViewSet, basename="model-versions")
router.register("prediction-logs", PredictionLogViewSet, basename="prediction-logs")

urlpatterns = [
    path("dashboard-overview/", DashboardOverviewView.as_view(), name="dashboard-overview"),
    path("analytics/", AnalyticsView.as_view(), name="analytics"),
    path("", include(router.urls)),
]
