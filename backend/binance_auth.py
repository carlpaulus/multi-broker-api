import hashlib
import hmac
import os
import time


class BinanceAuthHandler:
    """
    Handles authentication for the Binance REST API.

    Binance uses HMAC-SHA256 request signing — different from IB's session-based
    auth and Alpaca's simple API key headers.

    How it works:
      - Public endpoints (prices, order book): no auth required
      - Signed endpoints (orders, account): require timestamp + HMAC-SHA256 signature
        computed from the query string using the API secret as the key
      - All requests include the API key in the X-MBX-APIKEY header

    Signature formula:
        signature = HMAC_SHA256(secret_key, query_string + "&timestamp=" + ts)

    Environment variables required:
        BINANCE_API_KEY
        BINANCE_API_SECRET
        BINANCE_BASE_URL  (optional, default: https://api.binance.com for spot,
                           use https://fapi.binance.com for USD-M futures)
    """

    def __init__(self):
        self._api_key = os.environ["BINANCE_API_KEY"]
        self._api_secret = os.environ["BINANCE_API_SECRET"]

    def get_headers(self) -> dict:
        return {"X-MBX-APIKEY": self._api_key}

    def sign(self, params: dict) -> dict:
        """Adds timestamp and HMAC-SHA256 signature to a params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params
