# AgriSense Intelligence — Role-Based Access Control (RBAC) Matrix

| Capability / Module | SUPER_ADMIN | PLATFORM_ADMIN | ML_DATA_ADMIN | AGRONOMIST | FIELD_OFFICER | MARKET_ANALYST | FARMER |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Create/Promote `SUPER_ADMIN` | Yes | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** |
| Manage Farmers / Officers / Experts | Yes | Yes | Denied | Denied | Register Farmers | Denied | Denied |
| Approve / Reject ML Deployments | Yes | Denied | **Denied (Submit Only)** | Denied | Denied | Denied | Denied |
| Upload / Clean Datasets & Retrain ML | Yes | Denied | Yes | Denied | Denied | Denied | Denied |
| Audit Logs & System Configuration | Yes | Denied | Denied | Denied | Denied | Denied | Denied |
| Validate / Flag Crop & Disease ML | Yes | Denied | Denied | Yes | Denied | Denied | Denied |
| Publish Advisories & Crop Calendars | Yes | Yes | Denied | Yes | Denied | Denied | Read |
| Field Inspections & Farm Verify | Yes | Yes | Denied | Denied | **Assigned Farms Only** | Denied | Denied |
| Mandi Prices & Price Forecasting | Yes | Read | Read | Read | Read | **Full Write & Import** | Read |
| Own Farms, Soil, ML Predictions | Yes | Read | Denied | Read | **Assigned Farmers Only** | Denied | **Own Records Only** |
