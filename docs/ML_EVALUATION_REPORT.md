# AgriSense Intelligence — ML Model Evaluation Report

Generated directly from `ml/train_all.py` on the curated datasets in `datasets/`.

## 1. Crop Recommendation (`ml/train_crop_model.py`)
- **Dataset:** `datasets/crop_recommendation.csv` (18 Indian crops, NPK, temperature, humidity, pH, rainfall, soil_type, season)
- **Validation:** 80/20 Stratified Train/Test Split + 3-Fold StratifiedKFold GridSearchCV
- **Selected Model:** `RandomForestClassifier` (`n_estimators=120, max_depth=14, min_samples_split=4`)
  - Accuracy: **95.30%**
  - Macro Precision: **0.9551**
  - Macro Recall: **0.9530**
  - Macro F1-Score: **0.9525**

## 2. Crop Yield Prediction (`ml/train_yield_model.py`)
- **Dataset:** `datasets/crop_yield_india.csv` (3,200 Indian regional crop yield records)
- **Validation:** 80/20 Crop-Stratified Regression Split
- **Selected Model:** `HistGradientBoostingRegressor` (with `LinearRegression` baseline and `RandomForestRegressor` comparison)
  - MAE: **0.6224 t/ha**
  - RMSE: **1.4891 t/ha**
  - R²: **0.9957**
- **Note:** Predictions are explicitly labeled as statistical estimates with empirical 90% confidence intervals.

## 3. Plant Disease Vision Screening (`ml/train_disease_model.py`)
- **Dataset:** `datasets/leaf_samples/` (PlantVillage-compatible directory layout; 8 classes across Rice, Tomato, Cotton)
- **Validation:** 75/25 Stratified Split across 52-D HSV/RGB/ExG/Lesion/Texture/Spatial features
- **Selected Model:** `RandomForest_VisionFeatures` (compared against `NeuralNet_FeatureCNN_MLP`)
  - Accuracy: **76.25%**
  - Macro Precision: **0.7645**
  - Macro Recall: **0.7625**
  - Macro F1-Score: **0.7620**
- **Safety Controls:** Laplacian blur check, vegetation tissue ratio check, and automatic low-confidence (< 60%) uncertainty warning with one-click Agronomist review escalation.

## 4. Mandi Price Forecasting (`ml/train_price_forecast.py`)
- **Dataset:** `datasets/mandi_prices_india.csv` (180-day multi-market APMC time series)
- **Validation:** Chronological 21-day time-aware holdout (zero future data leakage)
- **Selected Model:** `RidgeTimeSeries`
  - MAE: **INR 78.44 / quintal**
  - RMSE: **INR 121.61 / quintal**
  - R²: **0.9995**
  - MAPE: **1.05%**
