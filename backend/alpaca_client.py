import os
from typing import Optional

import requests
from requests import Response
from pydantic import BaseModel, Field

from model import Asset, Quote, OptionContract, Order, OrderResponse
from broker_interface import BrokerInterface


# ---------------------------------------------------------------------------
# Internal Alpaca-specific models (raw API response shapes)
# These are only used for parsing — never exposed outside this file.
# ---------------------------------------------------------------------------

class _AlpacaQuote(BaseModel):
    ap: float
    as_: int = Field(alias="as")
    bp: float
    bs: int
    t: str


class _AlpacaQuotesResponse(BaseModel):
    quotes: dict[str, _AlpacaQuote]


class _AlpacaPosition(BaseModel):
    symbol: str
    qty: str
    side: str
    market_value: str
    avg_entry_price: str
    unrealized_pl: str
    current_price: str


class _AlpacaOptionContract(BaseModel):
    id: str
    symbol: str
    underlying_symbol: str
    type: str
    strike_price: str
    expiration_date: str


class _AlpacaOptionChainResponse(BaseModel):
    option_contracts: list[_AlpacaOptionContract]


class _AlpacaOrderResponse(BaseModel):
    id: str
    status: str
    symbol: str
    qty: Optional[str] = None
    filled_qty: Optional[str] = None
    side: str
    type: str
    time_in_force: str
    filled_avg_price: Optional[str] = None
    created_at: str


# ---------------------------------------------------------------------------
# AlpacaClient
# ---------------------------------------------------------------------------

class AlpacaClient(BrokerInterface):
    _BASE_URL = {
        "default": "https://paper-api.alpaca.markets",
        "data": "https://data.alpaca.markets",
    }

    def __init__(self, client_id: str = None, client_secret: str = None):
        self._client_id = client_id or os.environ["ALPACA_API_KEY"]
        self._client_secret = client_secret or os.environ["ALPACA_API_SECRET"]

    @property
    def _headers(self) -> dict:
        return {
            "APCA-API-KEY-ID": self._client_id,
            "APCA-API-SECRET-KEY": self._client_secret,
        }

    def _build_url(self, endpoint: str, target: str = "default") -> str:
        return self._BASE_URL[target] + endpoint

    @staticmethod
    def _parse(response: Response, model: type[BaseModel]) -> BaseModel:
        if response.status_code not in (200, 201):
            raise RuntimeError(f"ApiError {response.status_code}: {response.text}")
        return model.model_validate_json(response.text)

    # --- BrokerInterface implementation ------------------------------------

    def get_positions(self) -> list[Asset]:
        url = self._build_url("/v2/positions")
        response = requests.get(url, headers=self._headers)
        if response.status_code not in (200, 201):
            raise RuntimeError(f"ApiError {response.status_code}: {response.text}")
        raw = [_AlpacaPosition.model_validate(p) for p in response.json()]
        return [Asset(
            symbol=p.symbol,
            qty=p.qty,
            side=p.side,
            market_value=p.market_value,
            avg_entry_price=p.avg_entry_price,
            unrealized_pl=p.unrealized_pl,
            current_price=p.current_price,
        ) for p in raw]

    def get_last(self, tickers: list[str]) -> dict[str, Quote]:
        url = self._build_url(
            f"/v2/stocks/quotes/latest?symbols={','.join(tickers)}&feed=iex", "data"
        )
        response = requests.get(url, headers=self._headers)
        raw: _AlpacaQuotesResponse = self._parse(response, _AlpacaQuotesResponse)
        return {
            symbol: Quote(
                ask_price=q.ap,
                ask_size=q.as_,
                bid_price=q.bp,
                bid_size=q.bs,
                timestamp=q.t,
            )
            for symbol, q in raw.quotes.items()
        }

    def get_option_chain(self, ticker: str, strike: int) -> list[OptionContract]:
        url = self._build_url(
            f"/v2/options/contracts?underlying_symbols={ticker}"
            f"&status=active&type=call&style=american"
            f"&strike_price_gte={strike}&strike_price_lte={strike}"
        )
        response = requests.get(url, headers=self._headers)
        raw: _AlpacaOptionChainResponse = self._parse(response, _AlpacaOptionChainResponse)
        return [OptionContract(
            id=c.id,
            symbol=c.symbol,
            underlying_symbol=c.underlying_symbol,
            type=c.type,
            strike_price=c.strike_price,
            expiration_date=c.expiration_date,
        ) for c in raw.option_contracts]

    def place_order(self, order: Order) -> OrderResponse:
        url = self._build_url("/v2/orders")
        response = requests.post(url, json=order.model_dump(exclude_none=True), headers=self._headers)
        raw: _AlpacaOrderResponse = self._parse(response, _AlpacaOrderResponse)
        return OrderResponse(
            id=raw.id,
            status=raw.status,
            symbol=raw.symbol,
            qty=raw.qty,
            filled_qty=raw.filled_qty,
            side=raw.side,
            type=raw.type,
            time_in_force=raw.time_in_force,
            filled_avg_price=raw.filled_avg_price,
            created_at=raw.created_at,
        )
