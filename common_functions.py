import os
from openai import OpenAI
from config import config
import requests
import json
from dotenv import load_dotenv

# Step 1: Read .env and inject its key-values into Python's memory
load_dotenv(override=True)

def create_open_ai_client():
    client2 = OpenAI(
        base_url=config.LLM_SERVER_URL,
        api_key=config.API_KEY  # Required by OpenAI client, ignored by Ollama
    )
    return client2
def create_open_ai_stream_response(user_prompt, system_prompt, model_chosen=config.LOCAL_MODELS.QWEN_3B):  # FIXED: Added missing colon ':' at end of function definition
    client = create_open_ai_client()
    response = client.chat.completions.create(
        model=model_chosen,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.1,
        stream=True
    )
    return response

def create_stream_openrouter(
    user_prompt: str,
    system_prompt: str = "You are a helpful assistant.",
    api_key: str = None,
    model: str = "openrouter/free"
) -> str:
    """
    Streams the response from OpenRouter to stdout and returns the full response string.
    """
    api_key = api_key or os.getenv("OPEN_ROUTER_API_KEY")
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        # Optional metadata headers for OpenRouter rankings:
        # "HTTP-Referer": "https://your-site.com",
        # "X-Title": "Your App Name"
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "stream": True,
    }

    full_response = []
    print(f"DEBUG MODEL: '{payload.get('model')}'")
    print(f"DEBUG API: '{headers.get('Authorization')}'")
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

