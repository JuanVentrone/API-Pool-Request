from abc import ABC, abstractmethod


class PoolClient(ABC):
    @abstractmethod
    def fetch_workers(self) -> list[dict]:
        """Fetch raw worker records from the pool API."""

    def normalize_workers(self, raw_workers: list[dict]) -> list[dict]:
        return [self.normalize_worker(worker) for worker in raw_workers]

    @abstractmethod
    def normalize_worker(self, raw_worker: dict) -> dict:
        """Map pool-specific fields to the webhook payload format."""

    def build_payload(self, user: str) -> dict:
        raw_workers = self.fetch_workers()
        return {
            "User": user,
            "workerDatas": self.normalize_workers(raw_workers),
        }
