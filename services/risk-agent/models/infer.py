import os
import json
import numpy as np
import hashlib
import xgboost as xgb
import shap

class RiskModelInference:
    def __init__(self, model_path: str = '/app/model_artifacts/xgb_model.json', feature_names_path: str = '/app/model_artifacts/feature_names.json'):
        self.model_path = model_path
        self.feature_names_path = feature_names_path
        self.model = None
        self.explainer = None
        self.feature_names = None
        self.use_mock = True
        
        self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path) and os.path.exists(self.feature_names_path):
            try:
                self.model = xgb.XGBClassifier()
                self.model.load_model(self.model_path)
                with open(self.feature_names_path, 'r') as f:
                    self.feature_names = json.load(f)
                
                self.explainer = shap.TreeExplainer(self.model)
                self.use_mock = False
                print("Real XGBoost model loaded successfully.")
            except Exception as e:
                print(f"Error loading model: {e}")
                self.use_mock = True
        else:
            print("Model artifacts not found. Using deterministic mock model.")

    def _get_decision(self, score: float) -> str:
        if score < 0.3:
            return 'allow'
        elif score <= 0.7:
            return 'hold'
        else:
            return 'deny'

    def _mock_predict(self, features: dict) -> tuple[float, str, dict]:
        # Deterministic random based on device_fp to ensure repeatability
        device_fp = str(features.get('device_fp_hash', 'default'))
        seed = int(hashlib.md5(device_fp.encode()).hexdigest(), 16) % (2**32)
        np.random.seed(seed)
        
        base_risk = np.random.beta(2, 5) # Skewed towards lower values
        
        order_val = features.get('order_value_inr', 0)
        if order_val > 25000:
            base_risk += 0.2
            
        vel = features.get('ip_velocity_1h', 0)
        if vel > 10:
            base_risk += 0.3
            
        risk_score = float(np.clip(base_risk, 0.0, 1.0))
        decision = self._get_decision(risk_score)
        
        shap_values_dict = {
            'order_value_inr': float(np.random.uniform(-0.1, 0.3)),
            'ip_velocity_1h': float(np.random.uniform(-0.05, 0.4)),
            'account_tenure_days': float(np.random.uniform(-0.2, 0.1))
        }
        
        return risk_score, decision, shap_values_dict

    def predict(self, features: dict) -> tuple[float, str, dict]:
        if self.use_mock:
            return self._mock_predict(features)
            
        input_data = np.array([[features.get(f, 0) for f in self.feature_names]])
        risk_score = float(self.model.predict_proba(input_data)[0, 1])
        decision = self._get_decision(risk_score)
        
        try:
            shap_vals = self.explainer.shap_values(input_data)
            if isinstance(shap_vals, list):
                sv = shap_vals[1][0]
            else:
                sv = shap_vals[0]
            shap_values_dict = {self.feature_names[i]: float(sv[i]) for i in range(len(self.feature_names))}
        except Exception:
            shap_values_dict = {}
        
        return risk_score, decision, shap_values_dict

risk_model = RiskModelInference()
