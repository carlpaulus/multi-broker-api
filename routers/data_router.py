from fastapi import APIRouter, Depends

from backend.alpaca_client import AlpacaClient
from backend.dependencies import get_broker_client

router = APIRouter(prefix="/v1/data")


@router.get("/quotes")
def get_quotes(
    symbols: str = "SPY,AAPL",
    client: AlpacaClient = Depends(get_broker_client),
):
    tickers = [s.strip() for s in symbols.split(",")]
    return client.get_last(tickers)
