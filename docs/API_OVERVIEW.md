# AgriSense Intelligence — REST API Overview

Interactive OpenAPI 3.0 / Swagger documentation is served at `/api/docs/` and raw JSON schema at `/api/schema/`.

## Endpoint Groups

- **Auth & Profile (`/api/core/auth/`)**: `register/`, `login/`, `logout/`, `refresh/`, `forgot-password/`, `reset-password/`, `me/`
- **RBAC & Governance (`/api/core/`)**: `users/`, `roles/`, `permissions/`, `audit-logs/`, `system-config/`, `notifications/`, `advisories/`, `support-tickets/`
- **Agriculture Domain (`/api/agriculture/`)**: `farmers/`, `farms/`, `assignments/`, `soil-records/`, `weather/`, `crops/`, `crop-seasons/`, `irrigation/`, `inspections/`, `farming-plans/`
- **ML & Market Intelligence (`/api/intelligence/`)**: `dashboard-overview/`, `analytics/`, `crop-recommendations/`, `yield-predictions/`, `disease-detections/`, `disease-knowledge/`, `markets/`, `market-prices/`, `datasets/`, `ml-models/`, `model-versions/`, `prediction-logs/`
