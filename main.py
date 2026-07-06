import sys

from config import WEBHOOK_URL
from runner import discover_accounts, process_account


def main() -> int:
    accounts = discover_accounts()
    if not accounts:
        print(
            "No account configs found. Add a JSON file under keys/<pool>/ "
            "(see keys/binance/example.json)."
        )
        return 1

    print(f"Webhook: {WEBHOOK_URL}")
    errors = 0
    for pool_name, config_path in accounts:
        try:
            result = process_account(pool_name, config_path)
            print(
                f"[{result['pool']}] {result['configFile']} ({result['user']}): "
                f"enviados {result['workerCount']} workers -> HTTP {result['httpStatus']}"
                f"{result['payload']}"
            )
            print(f"    Respuesta webhook: {result['webhookResponse']}")
        except Exception as exc:
            errors += 1
            print(f"[{pool_name}] {config_path.name}: ERROR - {exc}", file=sys.stderr)

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
