import sys
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget, QLabel, QHeaderView, QHBoxLayout, QSplitter
)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QColor, QFont

from data_feed import StockTickBuffer
from ml_engine import CrossoverMLEngine
# NORMALIZED: Using the actual Angel One Live Feed
from angel_live_feed import LiveAngelFeed

UNIVERSE = [
    ("TATASTEEL", 154.20),
    ("PNB", 102.50),
    ("IOC", 138.40),
    ("BHEL", 228.10),
    ("SAIL", 118.60),
    ("IDEA", 34.80),
    ("IDFCFIRSTB", 78.40),
    ("GAIL", 172.90),
    ("NATIONALUM", 168.30),
    ("FEDERALBNK", 184.50)
]

class ActiveTrade:
    def __init__(self, symbol: str, trade_type: str, entry_price: float, entry_time: str):
        self.symbol = symbol
        self.trade_type = trade_type
        self.entry_price = entry_price
        self.entry_time = entry_time

class StockMarketDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NSE Live Stock Screener & AI/ML SMMA Crossover Trading System")
        self.resize(1550, 850)

        self.ml_engine = CrossoverMLEngine()
        self.buffers = {sym: StockTickBuffer(sym, price) for sym, price in UNIVERSE}
        self.active_trades = {}
        self.last_crossovers = {sym: None for sym, _ in UNIVERSE}

        self._init_ui()

        # NORMALIZED: Start Angel One WebSocket feed thread
        self.live_feed = LiveAngelFeed(self.buffers)
        self.live_feed.start()

        # UI Refresh loop
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_market_data)
        self.timer.start(800)

    def _init_ui(self):
        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)

        # Header Info Bar
        header_layout = QHBoxLayout()
        title_label = QLabel("📊 Live NSE Screener (₹30–₹500 | Bid/Ask Qty > 1,000,000 | SMMA 20/120 | ETQ Analytics)")
        title_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.status_label = QLabel("● Real-Time Angel One Live Feed Active")
        self.status_label.setStyleSheet("color: #00aa00; font-weight: bold; font-size: 12px;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.status_label)
        main_layout.addLayout(header_layout)

        # Splitter layout
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Screener Table
        screener_widget = QWidget()
        screener_layout = QVBoxLayout(screener_widget)
        screener_layout.addWidget(QLabel("<b>Active Market Screener & ML Signals:</b>"))
        
        self.table = QTableWidget()
        self.headers = [
            "Symbol", "LTP (₹)", "Bid (P / Qty)", "Ask (P / Qty)",
            "SMMA 20", "SMMA 120", "ETQ (5m / 20m / 60m)", "Avg LTP (20m / 60m)",
            "Signal", "AI/ML Decision", "Confidence", "Analysis / Rejection Reason"
        ]
        self.table.setColumnCount(len(self.headers))
        self.table.setHorizontalHeaderLabels(self.headers)
        self.table.setRowCount(len(UNIVERSE))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(11, QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        screener_layout.addWidget(self.table)
        splitter.addWidget(screener_widget)

        # Executed Trade Log Table
        trade_widget = QWidget()
        trade_layout = QVBoxLayout(trade_widget)
        trade_layout.addWidget(QLabel("<b>Executed Crossover Trades & PnL History:</b>"))
        
        self.trade_table = QTableWidget()
        self.trade_headers = ["Time", "Symbol", "Action", "Entry LTP (₹)", "Exit LTP (₹)", "PnL (₹)", "Result", "ML Validation"]
        self.trade_table.setColumnCount(len(self.trade_headers))
        self.trade_table.setHorizontalHeaderLabels(self.trade_headers)
        self.trade_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        trade_layout.addWidget(self.trade_table)
        splitter.addWidget(trade_widget)

        main_layout.addWidget(splitter)
        self.setCentralWidget(central_widget)

    def update_market_data(self):
        now_str = datetime.now().strftime("%H:%M:%S")

        for row_idx, (symbol, _) in enumerate(UNIVERSE):
            buf = self.buffers[symbol]
            stats = buf.get_analytics()

            # Signal determination
            current_signal = "BUY" if stats["smma_20"] >= stats["smma_120"] else "SELL"
            prev_cross = self.last_crossovers[symbol]

            # ML Validation
            ml_res = self.ml_engine.evaluate_crossover(
                signal_type=current_signal,
                ltq_surge=stats["ltq_surge_ratio"],
                obi=stats["obi"],
                spread_pct=stats["spread_pct"],
                etq_conc=stats["etq_5m"] / (stats["etq_60m"] / 12 + 1e-5)
            )

            # Detect and handle crossovers
            if prev_cross is not None and prev_cross != current_signal:
                self._handle_crossover(symbol, current_signal, stats["ltp"], now_str, ml_res["decision"])

            self.last_crossovers[symbol] = current_signal

            # Populate screener row
            self._set_cell(self.table, row_idx, 0, stats["symbol"], bold=True)
            self._set_cell(self.table, row_idx, 1, f"₹{stats['ltp']:.2f}")
            self._set_cell(self.table, row_idx, 2, f"₹{stats['bid_p']} | {stats['bid_q']:,}")
            self._set_cell(self.table, row_idx, 3, f"₹{stats['ask_p']} | {stats['ask_q']:,}")
            self._set_cell(self.table, row_idx, 4, f"{stats['smma_20']:.2f}")
            self._set_cell(self.table, row_idx, 5, f"{stats['smma_120']:.2f}")
            self._set_cell(self.table, row_idx, 6, f"{stats['etq_5m']:,} / {stats['etq_20m']:,} / {stats['etq_60m']:,}")
            self._set_cell(self.table, row_idx, 7, f"₹{stats['avg_ltp_20']} / ₹{stats['avg_ltp_60']}")
            
            sig_color = "#008800" if current_signal == "BUY" else "#cc0000"
            self._set_cell(self.table, row_idx, 8, current_signal, color=sig_color, bold=True)

            dec_color = "#008800" if ml_res["decision"] == "ACCEPT" else "#cc0000"
            self._set_cell(self.table, row_idx, 9, ml_res["decision"], color=dec_color, bold=True)
            self._set_cell(self.table, row_idx, 10, f"{ml_res['confidence']}%")
            self._set_cell(self.table, row_idx, 11, ml_res["reason"])

    def _handle_crossover(self, symbol, new_signal, ltp, time_str, ml_decision):
        if symbol in self.active_trades:
            trade = self.active_trades.pop(symbol)
            pnl = round(ltp - trade.entry_price if trade.trade_type == "BUY" else trade.entry_price - ltp, 2)
            res_str = "PROFIT" if pnl >= 0 else "LOSS"
            self._add_trade_log(time_str, symbol, f"{trade.trade_type} EXIT", trade.entry_price, ltp, pnl, res_str, ml_decision)

        self.active_trades[symbol] = ActiveTrade(symbol, new_signal, ltp, time_str)
        self._add_trade_log(time_str, symbol, f"{new_signal} ENTRY", ltp, ltp, 0.00, "EXECUTED", ml_decision)

    def _add_trade_log(self, time_str, symbol, action, entry_p, exit_p, pnl, result, ml_decision):
        row = self.trade_table.rowCount()
        self.trade_table.insertRow(row)
        
        pnl_color = "#008800" if pnl >= 0 else "#cc0000"
        self._set_cell(self.trade_table, row, 0, time_str)
        self._set_cell(self.trade_table, row, 1, symbol, bold=True)
        self._set_cell(self.trade_table, row, 2, action, bold=True)
        self._set_cell(self.trade_table, row, 3, f"₹{entry_p:.2f}")
        self._set_cell(self.trade_table, row, 4, f"₹{exit_p:.2f}" if "EXIT" in action else "---")
        self._set_cell(self.trade_table, row, 5, f"₹{pnl:+.2f}" if "EXIT" in action else "---", color=pnl_color, bold=True)
        self._set_cell(self.trade_table, row, 6, result, color=pnl_color, bold=True)
        self._set_cell(self.trade_table, row, 7, ml_decision)
        self.trade_table.scrollToBottom()

    def _set_cell(self, table, row, col, text, color=None, bold=False):
        item = QTableWidgetItem(str(text))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if bold:
            item.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        if color:
            item.setForeground(QColor(color))
        table.setItem(row, col, item)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StockMarketDashboard()
    window.show()
    sys.exit(app.exec())