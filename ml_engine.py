import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib

class CrossoverMLEngine:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self._bootstrap_model()

    def _bootstrap_model(self):
        """
        Synthesizes a baseline dataset reflecting market microstructure rules:
        - Higher LTQ Surge Ratio (> 1.25) -> higher breakout follow-through
        - Positive Order Book Imbalance (OBI) -> strong buy support
        - Negative OBI -> strong sell resistance
        """
        np.random.seed(42)
        n_samples = 2500
        
        # Features: [ltq_surge_ratio, order_book_imbalance, smma_spread_pct, etq_concentration]
        ltq_surge = np.random.uniform(0.3, 3.5, n_samples)
        obi = np.random.uniform(-1.0, 1.0, n_samples)
        spread_pct = np.random.uniform(0.01, 2.5, n_samples)
        etq_conc = np.random.uniform(0.5, 4.0, n_samples)
        
        X = np.column_stack([ltq_surge, obi, spread_pct, etq_conc])
        
        # Ground truth rule: High trade conviction + favorable depth imbalance = profitable crossover
        score = (ltq_surge * 0.4) + (obi * 0.35) + (etq_conc * 0.25)
        y = (score > 1.1).astype(int)
        
        self.model.fit(X, y)

    def evaluate_crossover(self, signal_type: str, ltq_surge: float, obi: float, spread_pct: float, etq_conc: float) -> dict:
        """
        Evaluates crossover signal and outputs Decision, Probability, and Qualitative Reasoning.
        """
        # Flip OBI perspective if evaluating a Short/Sell trade
        adjusted_obi = obi if signal_type == "BUY" else -obi
        
        features = np.array([[ltq_surge, adjusted_obi, spread_pct, etq_conc]])
        prob_profitable = self.model.predict_proba(features)[0][1]
        
        # Quantitative Decision Thresholds
        if prob_profitable >= 0.60 and ltq_surge >= 1.2:
            decision = "ACCEPT"
            reason = f"High conviction: LTQ surge at {ltq_surge:.2f}x baseline with favorable depth imbalance ({adjusted_obi:.2f})."
        else:
            decision = "AVOID"
            if ltq_surge < 1.0:
                reason = f"Avoid: Whipsaw risk - Trade size conviction low (LTQ ratio: {ltq_surge:.2f}x)."
            elif adjusted_obi < -0.15:
                reason = f"Avoid: Adverse market depth - Heavy opposing order book resistance ({adjusted_obi:.2f})."
            else:
                reason = "Avoid: Insufficient composite momentum across rolling windows."

        return {
            "decision": decision,
            "confidence": round(prob_profitable * 100, 1),
            "reason": reason
        }