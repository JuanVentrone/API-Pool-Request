import json
from pathlib import Path

from config import KEYS_DIR
from pools import POOL_REGISTRY
from sender import send_workers


def load_account_config(config_path: Path) -> dict:
    with config_path.open(encoding="utf-8") as file:
        return json.load(file)


def discover_accounts() -> list[tuple[str, Path]]:
    accounts: list[tuple[str, Path]] = []

    for pool_dir in sorted(KEYS_DIR.iterdir()):
        if not pool_dir.is_dir():
            continue
        pool_name = pool_dir.name.lower()
        if pool_name not in POOL_REGISTRY:
            continue

        for config_path in sorted(pool_dir.glob("*.json")):
            if config_path.name == "example.json":
                continue
            accounts.append((pool_name, config_path))

    return accounts


def process_account(pool_name: str, config_path: Path) -> dict:
    config = load_account_config(config_path)
    user_name = config["user_name"]

    pool_class = POOL_REGISTRY[pool_name]
    pool_client = pool_class(**config)
    payload = pool_client.build_payload(user_name)
    response = send_workers(payload)

    return {
        "pool": pool_name,
        "configFile": config_path.name,
        "user": user_name,
        "success": True,
        "workerCount": len(payload["workerDatas"]),
        "httpStatus": response.status_code,
        "webhookResponse": response.text,
        "payload": payload,
    }


def run_all() -> list[dict]:
    accounts = discover_accounts()
    results: list[dict] = []

    for pool_name, config_path in accounts:
        try:
            results.append(process_account(pool_name, config_path))
        except Exception as exc:
            user_name = None
            try:
                user_name = load_account_config(config_path).get("user_name")
            except Exception:
                pass
            results.append(
                {
                    "pool": pool_name,
                    "configFile": config_path.name,
                    "user": user_name,
                    "success": False,
                    "error": str(exc),
                }
            )

    return results
