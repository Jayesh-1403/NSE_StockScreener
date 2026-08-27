# Live NSE Stock Screener & AI/ML SMMA Crossover Trading System

## Architecture Overview
The system follows a modular, decoupled architecture:
1. **Data Ingestion Layer** (`angel_live_feed.py` / `yfinance_live_feed.py`): Multi-threaded background feed pushing real-time tick and order-depth data.
2. **Buffer & Analytics Layer** (`data_feed.py`): Computes Smoothed Moving Averages (SMMA 20/120), rolling Elapsed Traded Quantity (ETQ 5m/20m/60m), and Order Book Imbalance (OBI).
3. **AI/ML Validation Layer** (`ml_engine.py`): Validates crossover signals against market depth pressure, spread friction, and volume surges to suppress false breakouts.
4. **Presentation Layer** (`main.py`): Real-time GUI built with PyQt6, providing a dual-table interface for market screening and automated trade logging.

## Screening & Trade Criteria
- **Price Universe:** ₹30.00 to ₹500.00
- **Depth Requirement:** Cumulative Bid/Ask Quantity > 1,000,000 shares
- **Strategy:** Smoothed Moving Average (SMMA) 20 crossing SMMA 120
- **ML Filters:** OBI direction alignment, LTQ volume surge ratio, and bid-ask spread thresholding 

## Installation & Setup
```powershell
pip install PyQt6 pyotp smartapi-python websocket-client yfinance
python main.py