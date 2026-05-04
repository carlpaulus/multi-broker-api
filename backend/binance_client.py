import os

import requests

from model import Asset, Quote, Order, OrderResponse
from broker_interface import BrokerInterface
from binance_auth import BinanceAuthHandler


class BinanceClient(BrokerInterface):
    """
    Binance implementation of BrokerInterface.

    Supports both spot (api.binance.com) and USD-M futures (fapi.binance.com).
    Set BINANCE_BASE_URL accordingly.

    Note: get_option_chain() is not supported — Binance is a crypto exchange.
    Calling it will raise NotImplementedError (default from BrokerInterface).

    Environment variables required:
        BINANCE_API_KEY
        BINANCE_API_SECRET
        BINANCE_BASE_URL  (optional, default: https://api.binance.com)
    """

    def __init__(self):
        self._base_url = os.environ.get("BINANCE_BASE_URL", "https://api.binance.com")
        self._auth = BinanceAuthHandler()

    def _get_public(self, endpoint: str, params: dict = None) -> dict | list:
        response = requests.get(
            f"{self._base_url}{endpoint}",
            params=params or {},
        )
        if response.status_code != 200:
            raise RuntimeError(f"Binance ApiError {response.status_code}: {response.text}")
        return response.json()

    def _get_signed(self, endpoint: str, params: dict = None) -> dict | list:
        signed_params = self._auth.sign(params or {})
        response = requests.get(
            f"{self._base_url}{endpoint}",
            params=signed_params,
            headers=self._auth.get_headers(),
        )
        if response.status_code != 200:
            raise RuntimeError(f"Binance ApiError {response.status_code}: {response.text}")
        return response.json()

    def _post_signed(self, endpoint: str, params: dict = None) -> dict:
        signed_params = self._auth.sign(params or {})
        response = requests.post(
            f"{self._base_url}{endpoint}",
            params=signed_params,
            headers=self._auth.get_headers(),
        )
        if response.status_code not in (200, 201):
            raise RuntimeError(f"Binance ApiError {response.status_code}: {response.text}")
        return response.json()

    def get_positions(self) -> list[Asset]:
        # Spot: GET /api/v3/account → balances with non-zero qty
        # Futures: GET /fapi/v2/positionRisk → open positions
        raw = self._get_signed("/api/v3/account")
        return [
            Asset(
                symbol=b["asset"],
                qty=b["free"],
                side="long",
                market_value=b["free"],   # spot has no market value directly
                avg_entry_price="0",      # not available for spot holdings
                unrealized_pl="0",
                current_price="0",        # fetch separately via get_last() if needed
            )
            for b in raw.get("balances", [])
            if float(b["free"]) > 0 or float(b["locked"]) > 0
        ]

    def get_last(self, tickers: list[str]) -> dict[str, Quote]:
        # Binance bookTicker returns best bid/ask per symbol
        result = {}
        for ticker in tickers:
            raw = self._get_public("/api/v3/ticker/bookTicker", {"symbol": ticker})
            result[ticker] = Quote(
                ask_price=float(raw["askPrice"]),
                ask_size=int(float(raw["askQty"])),
                bid_price=float(raw["bidPrice"]),
                bid_size=int(float(raw["bidQty"])),
                timestamp="",  # bookTicker does not return a timestamp
            )
        return result

    def place_order(self, order: Order) -> OrderResponse:
        params = {
            "symbol": order.symbol,
            "side": order.side.upper(),
            "type": order.type.upper(),
            "timeInForce": order.time_in_force.upper(),
            "quantity": order.qty,
        }
        if order.limit_price:
            params["price"] = order.limit_price

        raw = self._post_signed("/api/v3/order", params)
        return OrderResponse(
            id=str(raw["orderId"]),
            status=raw["status"].lower(),
            symbol=raw["symbol"],
            qty=str(raw.get("origQty", "")),
            filled_qty=str(raw.get("executedQty", "")),
            side=raw["side"].lower(),
            type=raw["type"].lower(),
            time_in_force=raw["timeInForce"].lower(),
            filled_avg_price=str(raw.get("price", "")),
            created_at=str(raw.get("transactTime", "")),
        )
