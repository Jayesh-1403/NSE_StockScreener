import threading
import pyotp
import time
from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

class LiveAngelFeed(threading.Thread):
    def __init__(self, buffers_dict):
        super().__init__()
        self.daemon = True
        self.buffers = buffers_dict
        
        # ==========================================
        # ENTER YOUR CREDENTIALS HERE
        # ==========================================
        self.api_key = "YOUR_API_KEY_HERE"
        self.client_id = "YOUR_CLIENT_ID_HERE"
        self.password = "YOUR_PIN_HERE"
        self.totp_secret = "YOUR_TOTP_SECRET_HERE" 
        # ==========================================

        # Angel One Exchange Tokens for NSE Stocks
        self.token_map = {
            "3499": "TATASTEEL", "10666": "PNB", "1624": "IOC",
            "438": "BHEL", "2963": "SAIL", "14366": "IDEA",
            "11184": "IDFCFIRSTB", "4717": "GAIL", "6364": "NATIONALUM",
            "1023": "FEDERALBNK"
        }
        
        self.smartApi = SmartConnect(api_key=self.api_key)

    def run(self):
        try:
            print("Authenticating with Angel One...")
            totp = pyotp.TOTP(self.totp_secret).now()
            data = self.smartApi.generateSession(self.client_id, self.password, totp)
            
            if not data.get('status', False):
                print(f"Login Failed: {data.get('message', 'Unknown Error')}")
                return

            feed_token = self.smartApi.getfeedToken()
            jwt_token = data['data']['jwtToken']

            self.sws = SmartWebSocketV2(jwt_token, self.api_key, self.client_id, feed_token)
            self.sws.on_open = self.on_open
            self.sws.on_data = self.on_data
            self.sws.on_error = self.on_error
            self.sws.on_close = self.on_close
            
            print("Connecting to Live NSE WebSocket...")
            self.sws.connect()
        except Exception as e:
            print(f"Connection error: {e}")

    def on_open(self, wsapp):
        print("🟢 Connected to Live Market! Streaming Data...")
        token_list = list(self.token_map.keys())
        # Mode 4 = Full SNAPQUOTE data including best 5 bids/asks
        self.sws.subscribe("screener_app", 4, [{"exchangeType": 1, "tokens": token_list}])

    def on_close(self, wsapp):
        print("🔴 WebSocket connection closed.")

    def on_error(self, wsapp, error):
        print(f"WebSocket Error: {error}")

    def on_data(self, wsapp, message):
        try:
            token = str(message.get('token', ''))
            if token in self.token_map and 'last_traded_price' in message:
                symbol = self.token_map[token]
                buf = self.buffers[symbol]

                # Angel One sends prices in paise (divide by 100 for Rupees)
                ltp = message['last_traded_price'] / 100.0
                ltq = message.get('last_traded_quantity', 0)
                
                # Extract best bid/ask
                best_buy = message.get('best_5_buy_data', [{}])[0]
                best_sell = message.get('best_5_sell_data', [{}])[0]

                best_bid_p = best_buy.get('price', 0) / 100.0
                best_bid_q = best_buy.get('quantity', 0)
                best_ask_p = best_sell.get('price', 0) / 100.0
                best_ask_q = best_sell.get('quantity', 0)

                buf.push_tick(ltp, ltq, best_bid_p, best_bid_q, best_ask_p, best_ask_q)
        except Exception as e:
            print(f"Data processing error: {e}")