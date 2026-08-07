import json
import os
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, f1_score, precision_score, recall_score
import shap

def generate_synthetic_data(n_samples=50000, seed=42):
    np.random.seed(seed)
    
    device_fp_hash = np.random.randint(1000, 999999, size=n_samples)
    ip_velocity_1h = np.random.uniform(0, 50, size=n_samples)
    ip_velocity_24h = ip_velocity_1h + np.random.uniform(0, 150, size=n_samples)
    payment_method = np.random.randint(0, 4, size=n_samples)
    order_value_inr = np.random.uniform(100, 50000, size=n_samples)
    cod_flag = np.random.choice([0, 1], size=n_samples, p=[0.7, 0.3])
    account_tenure_days = np.random.randint(0, 3650, size=n_samples)
    historical_return_rate = np.random.uniform(0, 1, size=n_samples)
    device_fraud_rate_7d = np.random.uniform(0, 1, size=n_samples)
    
    # Target generation (approx 3.5% fraud rate)
    risk_score_raw = (
        (ip_velocity_1h / 50.0) * 0.2 +
        (order_value_inr / 50000.0) * 0.15 +
        (1.0 - (account_tenure_days / 3650.0)) * 0.1 +
        device_fraud_rate_7d * 0.4 +
        cod_flag * 0.05
    )
    risk_score_raw += np.random.normal(0, 0.1, size=n_samples)
    threshold = np.percentile(risk_score_raw, 96.5)
    y = (risk_score_raw > threshold).astype(int)
    
    X = np.column_stack((
        device_fp_hash, ip_velocity_1h, ip_velocity_24h, payment_method, 
        order_value_inr, cod_flag, account_tenure_days, 
        historical_return_rate, device_fraud_rate_7d
    ))
    
    return X, y

def main():
    print("Generating dataset...")
    X, y = generate_synthetic_data()
    print(f"Dataset shape: {X.shape}, Fraud rate: {y.mean():.4f}")
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    params = {
        'n_estimators': 300,
        'max_depth': 6,
        'learning_rate': 0.05,
        'subsample': 0.8,
        'objective': 'binary:logistic',
        'eval_metric': 'auc',
        'random_state': 42
    }
    
    print("Training XGBoost model...")
    model = xgb.XGBClassifier(**params)
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=50)
    
    preds_proba = model.predict_proba(X_test)[:, 1]
    preds = model.predict(X_test)
    
    print("Evaluation metrics:")
    print(f"AUC: {roc_auc_score(y_test, preds_proba):.4f}")
    print(f"F1: {f1_score(y_test, preds):.4f}")
    print(f"Precision: {precision_score(y_test, preds):.4f}")
    print(f"Recall: {recall_score(y_test, preds):.4f}")
    
    os.makedirs('/app/model_artifacts', exist_ok=True)
    model.save_model('/app/model_artifacts/xgb_model.json')
    
    feature_names = [
        "device_fp_hash", "ip_velocity_1h", "ip_velocity_24h", "payment_method", 
        "order_value_inr", "cod_flag", "account_tenure_days", 
        "historical_return_rate", "device_fraud_rate_7d"
    ]
    with open('/app/model_artifacts/feature_names.json', 'w') as f:
        json.dump(feature_names, f)
        
    print("Model saved to /app/model_artifacts/xgb_model.json")

if __name__ == "__main__":
    main()
