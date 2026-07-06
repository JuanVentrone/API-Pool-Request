import hashlib
import hmac
import time
from urllib.parse import urlencode

import requests

from pools.base import PoolClient

BINANCE_TIME_URL = "https://api.binance.com/api/v3/time"
BINANCE_WORKER_LIST_URL = "https://api.binance.com/sapi/v1/mining/worker/list"
PAGE_SIZE = 200


class BinancePool(PoolClient):
    def __init__(
        self,
        api_key: str,
        secret_key: str,
        user_name: str,
        algo: str = "sha256",
    ):
        self.api_key = api_key
        self.secret_key = secret_key
        self.user_name = user_name
        self.algo = algo
        self._time_offset_ms = 0

    def _sync_server_time(self) -> None:
        local_ms = int(time.time() * 1000)
        response = requests.get(BINANCE_TIME_URL, timeout=10)
        response.raise_for_status()
        self._time_offset_ms = response.json()["serverTime"] - local_ms

    def _timestamp(self) -> int:
        return int(time.time() * 1000) + self._time_offset_ms

    def _signed_get(self, params: dict, *, retry_on_clock_skew: bool = True) -> dict:
        signed_params = {
            **params,
            "timestamp": self._timestamp(),
            "recvWindow": 60000,
        }
        query = urlencode(signed_params)
        signature = hmac.new(
            self.secret_key.encode(),
            query.encode(),
            hashlib.sha256,
        ).hexdigest()
        url = f"{BINANCE_WORKER_LIST_URL}?{query}&signature={signature}"
        response = requests.get(
            url,
            headers={"X-MBX-APIKEY": self.api_key},
            timeout=30,
        )
        if not response.ok:
            try:
                detail = response.json()
            except ValueError:
                detail = response.text
            if (
                retry_on_clock_skew
                and isinstance(detail, dict)
                and detail.get("code") == -1021
            ):
                self._sync_server_time()
                return self._signed_get(params, retry_on_clock_skew=False)
            raise RuntimeError(
                f"Binance HTTP {response.status_code}: {detail}"
            )
        body = response.json()
        if body.get("code") == -1021 and retry_on_clock_skew:
            self._sync_server_time()
            return self._signed_get(params, retry_on_clock_skew=False)
        if body.get("code") != 0:
            raise RuntimeError(f"Binance API error: {body.get('msg', body)}")
        return body["data"]

    def fetch_workers(self) -> list[dict]:
        self._sync_server_time()
        workers: list[dict] = []
        page_index = 1

        while True:
            data = self._signed_get(
                {
                    "algo": self.algo,
                    "userName": self.user_name,
                    "pageIndex": page_index,
                    "pageSize": PAGE_SIZE,
                }
            )
            batch = data.get("workerDatas", [])
            workers.extend(batch)

            total = data.get("totalNum", 0)
            if len(workers) >= total or not batch:
                break
            page_index += 1

        return workers

    def normalize_worker(self, raw_worker: dict) -> dict:
        return {
            "workerName": raw_worker["workerName"],
            "status": raw_worker["status"],
            "hashRate": raw_worker["hashRate"],
            "dayHashRate": raw_worker["dayHashRate"],
            "rejectRate": round(float(raw_worker["rejectRate"]), 2),
            "lastShareTime": raw_worker["lastShareTime"],
        }
