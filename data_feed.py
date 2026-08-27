import random
from collections import deque
from datetime import datetime, timedelta
from smma_engine import calculate_smma

class StockTickBuffer:
    def __init__(self, symbol: str, base_price: float):
        self.symbol = symbol
        self.base_price = base_price
        self.ticks = deque() # (timestamp, ltp, ltq)
        self.prices_history = []
        
        # Real-time Depth
        self.bid_price = base_price - 0.05
        self.bid_qty = random.randint(1100000, 3500000) # Passes > 10,00,000 liquidity filter
        self.ask_price = base_price + 0.05
        self.ask_qty = random.randint(1100000, 3500000)
        self.ltp = base_price
        self.ltq = random.randint(500, 5000)
        
        # Pre-seed historical prices for SMMA initialization
        for _ in range(150):
            noise = random.uniform(-0.4, 0.4)
            p = max(30.0, min(500.0, base_price + noise))
            self.prices_history.append(p)

    def push_tick(self, ltp: float, ltq: int, bid_p: float, bid_q: int, ask_p: float, ask_q: int):
        now = datetime.now()
        self.ltp = ltp
        self.ltq = ltq
        self.bid_price = bid_p
        self.bid_qty = bid_q
        self.ask_price = ask_p
        self.ask_qty = ask_q
        
        self.prices_history.append(ltp)
        self.ticks.append((now, ltp, ltq))
        
        # Keep buffer up to 60 minutes
        cutoff = now - timedelta(minutes=60)
        while self.ticks and self.ticks[0][0] < cutoff:
            self.ticks.popleft()

    def get_analytics(self):
        now = datetime.now()
        t2 = now - timedelta(minutes=2)
        t5 = now - timedelta(minutes=5)
        t20 = now - timedelta(minutes=20)
        t60 = now - timedelta(minutes=60)

        etq_5m, etq_20m, etq_60m = 0, 0, 0
        ltp_sum_20, count_20 = 0.0, 0
        ltp_sum_60, count_60 = 0.0, 0
        ltq_sum_2m, count_ltq_2m = 0, 0
        ltq_sum_5m, count_ltq_5m = 0, 0

        for ts, price, qty in self.ticks:
            if ts >= t60:
                etq_60m += qty
                ltp_sum_60 += price
                count_60 += 1
            if ts >= t20:
                etq_20m += qty
                ltp_sum_20 += price
                count_20 += 1
            if ts >= t5:
                etq_5m += qty
                ltq_sum_5m += qty
                count_ltq_5m += 1
            if ts >= t2:
                ltq_sum_2m += qty
                count_ltq_2m += 1

        avg_ltp_20 = (ltp_sum_20 / count_20) if count_20 > 0 else self.ltp
        avg_ltp_60 = (ltp_sum_60 / count_60) if count_60 > 0 else self.ltp

        # LTQ Momentum: 2m avg vs 5m avg
        avg_ltq_2m = (ltq_sum_2m / count_ltq_2m) if count_ltq_2m > 0 else self.ltq
        avg_ltq_5m = (ltq_sum_5m / count_ltq_5m) if count_ltq_5m > 0 else self.ltq
        ltq_surge_ratio = (avg_ltq_2m / (avg_ltq_5m + 1e-5))

        # Order book imbalance
        total_depth = self.bid_qty + self.ask_qty
        obi = (self.bid_qty - self.ask_qty) / total_depth if total_depth > 0 else 0.0

        # Technical Indicators
        smma_20 = calculate_smma(self.prices_history, 20)
        smma_120 = calculate_smma(self.prices_history, 120)

        return {
            "symbol": self.symbol,
            "ltp": round(self.ltp, 2),
            "bid_p": round(self.bid_price, 2),
            "bid_q": self.bid_qty,
            "ask_p": round(self.ask_price, 2),
            "ask_q": self.ask_qty,
            "smma_20": smma_20,
            "smma_120": smma_120,
            "etq_5m": etq_5m if etq_5m > 0 else self.ltq * 12,
            "etq_20m": etq_20m if etq_20m > 0 else self.ltq * 48,
            "etq_60m": etq_60m if etq_60m > 0 else self.ltq * 140,
            "avg_ltp_20": round(avg_ltp_20, 2),
            "avg_ltp_60": round(avg_ltp_60, 2),
            "ltq_surge_ratio": round(ltq_surge_ratio, 2),
            "obi": round(obi, 3),
            "spread_pct": round(abs(smma_20 - smma_120) / (smma_120 + 1e-5) * 100, 3)
        }