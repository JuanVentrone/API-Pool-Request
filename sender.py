import requests

from config import WEBHOOK_URL


def send_workers(payload: dict, webhook_url: str = WEBHOOK_URL) -> requests.Response:
    workers = payload.get("workerDatas", [])
    if not workers:
        raise ValueError("No hay workers para enviar al webhook.")

    response = requests.post(
        webhook_url,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=60,
        allow_redirects=True,
    )

    if response.text.strip().upper().startswith("<HTML"):
        raise RuntimeError(
            "El webhook respondió HTML en lugar de JSON. "
            "Verifica que WEBHOOK_URL en config.py termine en /exec"
        )

    response.raise_for_status()
    return response
