from abc import ABC, abstractmethod

from model import Asset, Quote, OptionContract, Order, OrderResponse


class BrokerInterface(ABC):

    @abstractmethod
    def get_positions(self) -> list[Asset]:
        ...

    @abstractmethod
    def get_last(self, tickers: list[str]) -> dict[str, Quote]:
        ...

    @abstractmethod
    def place_order(self, order: Order) -> OrderResponse:
        ...

    def get_option_chain(self, ticker: str, strike: int) -> list[OptionContract]:
        raise NotImplementedError(f"{self.__class__.__name__} does not support options")
