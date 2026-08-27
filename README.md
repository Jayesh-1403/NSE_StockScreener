# 📈 Live NSE Stock Screener & AI/ML Trading System

An advanced, low-latency stock screener and automated algorithmic trading dashboard built for the National Stock Exchange (NSE). This system identifies Smoothed Moving Average (SMMA) crossovers in real-time and validates trade setups using a custom Machine Learning engine based on order book microstructure and volume surges.

## 🚀 Core Features
*   **Real-Time Data Ingestion:** Multi-threaded architecture utilizing Angel One SmartAPI / WebSocket for live tick-by-tick data.
*   **AI/ML Trade Validation:** Analyzes Order Book Imbalance (OBI), Elapsed Traded Quantity (ETQ), and spread friction to accept high-probability trades and reject false breakouts.
*   **Dynamic Market Screener:** Tracks a filtered universe of stocks (₹30–₹500 range, Bid/Ask Depth > 1M shares) updating in milliseconds.
*   **Automated Trade Logging:** Instantly calculates entries, exits, and realized PnL directly on the dashboard.
*   **Asynchronous GUI:** Built with PyQt6, ensuring the UI remains highly responsive during heavy data streaming and ML computations.

## 🧠 System Architecture
The codebase is decoupled into 4 primary layers for high scalability and clean maintenance:
1.  **`angel_live_feed.py`**: Handles WebSocket connections, JWT authentication, and raw data streaming.
2.  **`data_feed.py`**: Computes rolling metrics ($O(1)$ complexity buffers) including SMMA 20/120 and 5m/20m/60m ETQ.
3.  **`ml_engine.py`**: The decision engine. Rejects whipsaw trades in low-liquidity environments using Explainable AI (XAI) thresholds.
4.  **`main.py`**: The presentation controller managing the dual-table PyQt6 layout.

## 🛠️ Tech Stack
*   **Language:** Python 3.x
*   **UI Framework:** PyQt6
*   **Data & APIs:** Angel One SmartAPI, `yfinance` (fallback), `websocket-client`
*   **Packaging:** PyInstaller (Compiled to standalone `.exe`)

## 📥 Installation & Usage
A compiled standalone application is available in the **Releases** section for immediate evaluation without requiring a Python setup.

To run from source:
```bash
pip install PyQt6 yfinance pyotp smartapi-python websocket-client
python main.py
