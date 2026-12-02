# AgriSense Intelligence — System Architecture

## Layered Design
1. **Presentation Layer (`frontend/`)**: React 18, TypeScript, Tailwind CSS, Lucide React, Recharts, React Hook Form, React Router, Axios with automatic JWT refresh interceptor, and EN/Telugu i18n context.
2. **API & Security Layer (`backend/core/`)**: Custom `User` model, 7-tier RBAC (`Role`, `Permission`, `RolePermission`, `UserRole`), SimpleJWT access/refresh with token blacklisting, `LoginRateThrottle`, `AuditLog`, `SystemConfiguration`, and ReportLab PDF / CSV export builders.
3. **Agricultural Domain Layer (`backend/agriculture/`)**: `FarmerProfile`, `Farm` (with Acres/Hectares/Guntas conversion), `FarmAssignment` (Field Officer scoping), `SoilRecord` (explicit Laboratory vs Estimated tracking), `WeatherRecord` (OpenWeatherMap API with labeled Demo Mode fallback), `Crop`, `CropSeason`, FAO-56 `IrrigationRecommendation` engine, `FieldInspection`, and `FarmingPlan`.
4. **ML & Market Intelligence Layer (`backend/intelligence/` + `ml/`)**: Trained Scikit-learn pipelines persisted in `ml/artifacts/`, `Dataset` EDA/cleaning interface, `ModelVersion` governance (requiring `SUPER_ADMIN` approval before deployment), `PredictionLog`, `DiseaseDetection` + `DiseaseKnowledge`, and `Market`/`CommodityPrice`/`PriceForecast` with explicit `ACTUAL_REPORTED` vs `FORECASTED_FUTURE_PRICE` separation.
5. **Persistence Layer**: PostgreSQL 16 (configured via `.env` and `docker-compose.yml`) with SQLite local development/test support.
