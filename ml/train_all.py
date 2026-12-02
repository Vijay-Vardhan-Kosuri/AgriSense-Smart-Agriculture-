"""Train all AgriSense Intelligence ML models and print evaluation summaries."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datasets.prepare_datasets import prepare_all
from ml.train_crop_model import train_crop_recommendation
from ml.train_disease_model import train_disease_model
from ml.train_price_forecast import train_price_forecasting
from ml.train_yield_model import train_yield_prediction


def main() -> None:
    print("1. Preparing agricultural datasets...")
    ds = prepare_all()
    for k, v in ds.items():
        print(f"   - {k}: {v}")

    print("2. Training Crop Recommendation models...")
    crop_res = train_crop_recommendation()
    print("   Selected:", crop_res["selected_model"], crop_res["model_comparison"][crop_res["selected_model"]])

    print("3. Training Yield Prediction models...")
    yield_res = train_yield_prediction()
    print("   Selected:", yield_res["selected_model"], yield_res["model_comparison"][yield_res["selected_model"]])

    print("4. Training Plant Disease Vision models...")
    disease_res = train_disease_model()
    print("   Selected:", disease_res["selected_model"], disease_res["model_comparison"][disease_res["selected_model"]])

    print("5. Training Mandi Price Forecasting models...")
    price_res = train_price_forecasting()
    print("   Selected:", price_res["selected_model"], price_res["model_comparison"][price_res["selected_model"]])


if __name__ == "__main__":
    main()
