import os
import google.generativeai as genai

async def generate_explanation(risk_score: float, decision: str, shap_values: dict, features: dict) -> str:
    top_features = sorted(shap_values.items(), key=lambda x: abs(x[1]), reverse=True)[:3]
    
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        try:
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            prompt = f"""
            You are a TrustGuard Risk Agent explaining a transaction decision to a fraud analyst.
            Risk Score: {risk_score:.2f} (0-1)
            Decision: {decision}
            Top SHAP Feature impacts: {top_features}
            Raw Features: {features}
            
            Write a concise, 1-2 sentence explanation of why this transaction was {decision}.
            Reference specific feature values if they are highly anomalous (like high velocity, large order value, or new account).
            """
            response = await model.generate_content_async(prompt)
            return response.text.strip()
        except Exception as e:
            pass # Fall back to template
            
    reasoning = []
    
    if features.get('ip_velocity_1h', 0) > 15:
        reasoning.append(f"Device showing {features.get('ip_velocity_1h')} transactions in last hour — abnormally high velocity.")
    
    if features.get('order_value_inr', 0) > 20000 and features.get('account_tenure_days', 365) < 7:
        reasoning.append(f"First-time buyer attempting ₹{features.get('order_value_inr')} order on a {features.get('account_tenure_days')}-day-old account.")
        
    if features.get('device_fraud_rate_7d', 0) > 0.1:
        reasoning.append(f"Device has a high historical fraud rate ({features.get('device_fraud_rate_7d')*100:.1f}% in 7 days).")
        
    if not reasoning:
        top_f = top_features[0][0] if top_features else 'an unknown feature'
        reasoning.append(f"Transaction exhibits standard risk patterns. SHAP indicates {top_f} as the most influential feature.")
        
    prefix = f"Transaction {decision.upper()} (Score: {risk_score:.2f}). "
    return prefix + " ".join(reasoning)
