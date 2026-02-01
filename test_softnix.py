from __future__ import annotations

import json
from os import getenv

import httpx


MODELS_URL = "https://genai.softnix.ai/external/openai/models"
CHAT_URL = "https://genai.softnix.ai/external/openai/chat/completions"


def _get_api_key() -> str:
    if api_key := getenv("SOFTNIX_API_KEY"):
        return api_key
    raise RuntimeError(
        "Missing SOFTNIX_API_KEY. Set it before running this test."
    )


def _auth_headers(api_key: str) -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }


def _pretty(obj: object) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=True)


def test_list_models() -> None:
    api_key = _get_api_key()
    with httpx.Client(timeout=15.0) as client:
        response = client.post(MODELS_URL, headers=_auth_headers(api_key))
        if response.status_code == 405:
            response = client.get(MODELS_URL, headers=_auth_headers(api_key))
    response.raise_for_status()
    data = response.json()
    print("Models response:")
    print(_pretty(data))


def test_chat_completion() -> None:
    api_key = _get_api_key()
    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "Hello, world!"}],
        "stream": False,
    }
    with httpx.Client(timeout=30.0) as client:
        response = client.post(CHAT_URL, headers=_auth_headers(api_key), json=payload)
    response.raise_for_status()
    data = response.json()
    print("Chat response:")
    print(_pretty(data))


if __name__ == "__main__":
    test_list_models()
    test_chat_completion()
