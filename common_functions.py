import os
from pathlib import Path
from typing import Any

from openai import OpenAI
from config import config
import requests
import json


CONFIG_FILE = Path(__file__).with_name("common_functions_config.json")


def _load_call_settings() -> dict[str, Any]:
    settings = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
    if not isinstance(settings, dict):
        raise ValueError(f"LLM config must contain a JSON object: {CONFIG_FILE}")
    return settings


def create_open_ai_client() -> OpenAI:
    client2 = OpenAI(
        base_url=config.LLM_SERVER_URL,
        api_key=config.OPEN_AI_API_KEY or "local-server",
    )
    return client2


def create_open_ai_stream_response(
    user_prompt: str,
    system_prompt: str | None = None,
    model_chosen: str | None = None,
    temperature: float | None = None,
) -> Any:
    settings = _load_call_settings()
    client = create_open_ai_client()
    response = client.chat.completions.create(
        model=model_chosen or settings["local_model"],
        messages=[
            {
                "role": "system",
                "content": system_prompt or settings["local_system_prompt"],
            },
            {"role": "user", "content": user_prompt}
        ],
        temperature=(
            settings["local_temperature"] if temperature is None else temperature
        ),
        stream=True
    )
    return response


def create_stream_openrouter(
    user_prompt: str,
    system_prompt: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    temperature: float | None = None,
) -> str:
    """
    Streams the response from OpenRouter to stdout and returns the full response string.
    """
    settings = _load_call_settings()
    api_key = api_key or os.getenv("OPEN_ROUTER_API_KEY") or config.OPENROUTER_API_KEY
    if not api_key:
        raise RuntimeError("OPEN_ROUTER_API_KEY is missing.")
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        # Optional metadata headers for OpenRouter rankings:
        # "HTTP-Referer": "https://your-site.com",
        # "X-Title": "Your App Name"
    }
    
    payload = {
        "model": model or settings["openrouter_model"],
        "messages": [
            {
                "role": "system",
                "content": system_prompt or settings["openrouter_system_prompt"],
            },
            {"role": "user", "content": user_prompt}
        ],
        "temperature": (
            settings["openrouter_temperature"] if temperature is None else temperature
        ),
        "stream": True,
    }

    full_response = []
    print(f"DEBUG MODEL: '{payload.get('model')}'")
    with requests.post(url, headers=headers, json=payload, stream=True) as response:
        response.raise_for_status()
        
        for line in response.iter_lines():
            if not line:
                continue
            
            line_str = line.decode("utf-8").strip()
            
            # Skip SSE keep-alives (lines starting with ':')
            if line_str.startswith(":") or not line_str.startswith("data: "):
                continue

            data_str = line_str[6:].strip()
            if data_str == "[DONE]":
                break

            try:
                chunk = json.loads(data_str)
                delta = chunk["choices"][0]["delta"]
                content = delta.get("content", "")
                
                if content:
                    print(content, end="", flush=True)
                    full_response.append(content)
            except (json.JSONDecodeError, KeyError, IndexError):
                continue

    print()  # Add a newline after streaming finishes
    return "".join(full_response)


# Usage Example
"""
if __name__ == "__main__":
    key = os.getenv("OPENROUTER_API_KEY", "YOUR_API_KEY")
    
    sys_msg = "You are a witty tech tutor. Keep answers concise."
    usr_msg = "Explain what a streaming API is in two sentences."

    print("--- Streaming Output ---")
    result = create_stream_openrouter(usr_msg, system_prompt=sys_msg, api_key=key)

    print("\n--- Captured Return Value ---")
    print(f"Stored {len(result)} characters in 'result'.")
"""

