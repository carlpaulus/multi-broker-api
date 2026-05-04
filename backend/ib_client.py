import os

import requests

from model import Asset, Quote, OptionContract, Order, OrderResponse
from broker_interface import BrokerInterface
from ib_auth import IBAuthHandler


class IBClient(BrokerInterface):
    """
    Interactive Brokers implementation of BrokerInterface.

    Uses the IB Client Portal REST API (v1).
    Requires the CP Gateway to be running locally — see IBAuthHandler for setup.

    Environment variables required:
        IB_ACCOUNT_ID    Your IB account ID (e.g. U1234567)
        IB_GATEWAY_HOST  (optional, default: localhost)
        IB_GATEWAY_PORT  (optional, default: 5000)
    """

    def __init__(self):
        self._account_id = os.environ["IB_ACCOUNT_ID"]
        self._auth = IBAuthHandler()
        if not self._auth.check_auth_status():
            raise RuntimeError(
                "IB CP Gateway is not authenticated. "
                "Start the gateway and log in via the browser first."
            )
        self._auth.ensure_brokerage_session()
        self._auth.start_tickle()
        self._base_url = self._auth.get_base_url()

    def _get(self, endpoint: str) -> dict:
        response = requests.get(
            f"{self._base_url}{endpoint}",
            headers=self._auth.get_headers(),
            verify=False,
        )
        if response.status_code != 200:
            raise RuntimeError(f"IB ApiError {response.status_code}: {response.text}")
        return response.json()

    def _post(self, endpoint: str, payload: dict) -> dict:
        response = requests.post(
            f"{self._base_url}{endpoint}",
            json=payload,
            headers=self._auth.get_headers(),
            verify=False,
        )
        if response.status_code not in (200, 201):
            raise RuntimeError(f"IB ApiError {response.status_code}: {response.text}")
        return response.json()

    def get_positions(self) -> list[Asset]:
        # IB returns positions paginated under /portfolio/{accountId}/positions/{pageId}
        # TODO: handle pagination for large portfolios
        raw = self._get(f"/portfolio/{self._account_id}/positions/0")
        return [Asset(
            symbol=p["ticker"],
            qty=str(p["position"]),
            side="long" if p["position"] > 0 else "short",
            market_value=str(p["mktValue"]),
            avg_entry_price=str(p["avgCost"]),
            unrealized_pl=str(p["unrealizedPnl"]),
            current_price=str(p["mktPrice"]),
        ) for p in raw]

    def get_last(self, tickers: list[str]) -> dict[str, Quote]:
        # IB market data requires conids (contract IDs), not ticker symbols.
        # A real implementation would first resolve tickers → conids via /trsrv/stocks.
        # TODO: implement ticker → conid resolution
        raise NotImplementedError(
            "IB market data requires resolving tickers to conids first. "
            "Implement ticker→conid resolution via GET /trsrv/stocks."
        )

    def get_option_chain(self, ticker: str, strike: int) -> list[OptionContract]:
        # IB option chains are fetched by conid via /iserver/secdef/search then
        # /iserver/secdef/strikes and /iserver/secdef/info
        # TODO: implement conid-based option chain retrieval
        raise NotImplementedError("IB option chain retrieval not yet implemented.")

    def place_order(self, order: Order) -> OrderResponse:
        payload = {
            "acctId": self._account_id,
            "conid": 0,  # TODO: resolve symbol → conid before placing order
            "orderType": order.type.upper(),
            "side": order.side.upper(),
            "quantity": float(order.qty) if order.qty else None,
            "tif": order.time_in_force.upper(),
            "price": float(order.limit_price) if order.limit_price else None,
        }
        raw = self._post(f"/iserver/account/{self._account_id}/orders",
                         {"orders": [payload]})
        first = raw[0] if isinstance(raw, list) else raw
        return OrderResponse(
            id=str(first.get("order_id", "")),
            status=first.get("order_status", "submitted"),
            symbol=order.symbol,
            qty=order.qty,
            filled_qty=None,
            side=order.side,
            type=order.type,
            time_in_force=order.time_in_force,
            filled_avg_price=None,
            created_at="",
        )
