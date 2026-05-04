from fastapi import APIRouter, Depends

from backend.alpaca_client import AlpacaClient
from backend.dependencies import get_broker_client

router = APIRouter(prefix="/v1/positions")


@router.get("/")
def get_positions(client: AlpacaClient = Depends(get_broker_client)):
    return client.get_positions()
