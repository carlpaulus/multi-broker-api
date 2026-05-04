from typing import Optional
from pydantic import BaseModel


class Quote(BaseModel):
    ask_price: float
    ask_size: int
    bid_price: float
    bid_size: int
    timestamp: str


class Asset(BaseModel):
    symbol: str
    qty: str
    side: str
    market_value: str
    avg_entry_price: str
    unrealized_pl: str
    current_price: str


class OptionContract(BaseModel):
    id: str
    symbol: str
    underlying_symbol: str
    type: str
    strike_price: str
    expiration_date: str


class TakeProfit(BaseModel):
    limit_price: str


class StopLoss(BaseModel):
    stop_price: str


class Order(BaseModel):
    symbol: str
    qty: Optional[str] = None
    notional: Optional[str] = None
    side: str
    type: str
    time_in_force: str
    limit_price: Optional[str] = None
    stop_price: Optional[str] = None
    extended_hours: Optional[bool] = False
    order_class: Optional[str] = None
    take_profit: Optional[TakeProfit] = None
    stop_loss: Optional[StopLoss] = None


class OrderResponse(BaseModel):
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
