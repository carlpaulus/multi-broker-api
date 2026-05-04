from fastapi import APIRouter, Depends, Query

from backend.alpaca_client import AlpacaClient
from backend.dependencies import get_broker_client

router = APIRouter(prefix="/v1/options")


@router.get("/{ticker}")
def get_option_chain(
    ticker: str,
    strike: int = Query(..., description="Strike price to filter on"),
    client: AlpacaClient = Depends(get_broker_client),
):
    return client.get_option_chain(ticker, strike)
