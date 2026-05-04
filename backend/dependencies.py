import os
from functools import lru_cache

from broker_interface import BrokerInterface


@lru_cache
def get_broker_client() -> BrokerInterface:
    """
    Returns the broker client selected by the BROKER environment variable.

    Supported values:
        BROKER=alpaca   → AlpacaClient (default)
        BROKER=ib       → IBClient (requires IB CP Gateway running locally)
        BROKER=binance  → BinanceClient
    """
    broker = os.environ.get("BROKER", "alpaca").lower()

    if broker == "alpaca":
        from alpaca_client import AlpacaClient
        return AlpacaClient()
    elif broker == "ib":
        from ib_client import IBClient
        return IBClient()
    elif broker == "binance":
        from binance_client import BinanceClient
        return BinanceClient()
    else:
        raise ValueError(f"Unknown broker '{broker}'. Choose from: alpaca, ib, binance.")
