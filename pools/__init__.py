from pools.base import PoolClient
from pools.binance import BinancePool

POOL_REGISTRY: dict[str, type[PoolClient]] = {
    "binance": BinancePool,
}
