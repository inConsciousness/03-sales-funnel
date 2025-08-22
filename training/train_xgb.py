import xgboost as xgb
import pandas as pd
from config import config
import logging

logging.basicConfig(level=getattr(logging, config.log_level))

def train_xgb_model(data_path, max_depth=6, n_estimators=400):
    # Load data
    data = pd.read_parquet(data_path)
    
    # Train model
    model = xgb.XGBClassifier(max_depth=max_depth, n_estimators=n_estimators)
    model.fit(data.drop('target', axis=1), data['target'])
    
    # Save model
    model.save_model(f"{config.model_path}/sales_funnel_model.json")
    logging.info("Model trained and saved")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--max_depth', type=int, default=6)
    parser.add_argument('--n_estimators', type=int, default=400)
    args = parser.parse_args()
    train_xgb_model(args.data, args.max_depth, args.n_estimators)
