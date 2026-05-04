from fastapi import APIRouter, Depends

from backend.alpaca_client import AlpacaClient
from backend.dependencies import get_broker_client
from backend.model import Order

router = APIRouter(prefix="/v1/orders")


@router.post("/")
def place_order(order: Order, client: AlpacaClient = Depends(get_broker_client)):
    return client.place_order(order)
