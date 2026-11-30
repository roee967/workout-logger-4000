# config.py
import os
from enum import Enum
from dotenv import load_dotenv

# Step 1: Read .env and inject its key-values into Python's memory
load_dotenv(override=True)
# Step 2: Define your fixed models so VS Code knows them for Ctrl+Space
class local_models(str, Enum):
    QWEN_7B = "qwen2.5:7b-instruct"
    QWEN_3B = "qwen2.5:3b"
    QWEN_15B = "qwen2.5:1.5b"
    LLAMA_3B = "llama3.2:3b"
    DEEPSEEK_8B = "deepseek-r1:8b"

class openrouter_models(str, Enum):
    NVIDIA_Nemotron_3_Ultra_550b = "nvidia/nemotron-3-ultra-550b-a55b:free"
    OX_ALPHA = "stealth/ox-alpha"
    SPACE_BUNNY = "stealth/space-bunny-alpha"
    GOOGLE_GEMMA_4 = "google/gemma-4-31b-it:free"
    LAGUNA_S_2 = "poolside/laguna-s-2.1:free"
    INKLING = "thinkingmachines/inkling:free"
    Z_AI_GLM_5 = "z-ai/glm-5.2:free"
    GPT_4o_mini = "openai/gpt-4o-mini"


# Step 3: Bundle everything into one object
class Config:
    # Read from memory; default to empty string if missing
    OPEN_AI_API_KEY: str = os.getenv("OPEN_AI_API_KEY", "")

    OPENROUTER_API_KEY: str = os.getenv("OPEN_ROUTER_API_KEY", "")
    
    # Read from memory; default to local URL if missing
    LLM_SERVER_URL: str = os.getenv("LLM_SERVER_URL", "http://localhost:11434")
    
    # Attach the Enum so you can access config.MODELS
    LOCAL_MODELS = local_models

    OPENROUTER_MODELS = openrouter_models

# Step 4: Instantiated once so you can `from config import config` anywhere
config = Config()