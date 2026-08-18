# config.py
import os
from enum import Enum
from dotenv import load_dotenv

# Step 1: Read .env and inject its key-values into Python's memory
load_dotenv()

# Step 2: Define your fixed models so VS Code knows them for Ctrl+Space
class Models(str, Enum):
    QWEN_7B = "qwen2.5:7b-instruct"
    QWEN_3B = "qwen2.5:3b"
    LLAMA_3B = "llama3.2:3b"
    DEEPSEEK_8B = "deepseek-r1:8b"

# Step 3: Bundle everything into one object
class Config:
    # Read from memory; default to empty string if missing
    API_KEY: str = os.getenv("API_KEY", "")
    
    # Read from memory; default to local URL if missing
    LLM_SERVER_URL: str = os.getenv("LLM_SERVER_URL", "http://localhost:11434")
    
    # Attach the Enum so you can access config.MODELS
    MODELS = Models

# Step 4: Instantiated once so you can `from config import config` anywhere
config = Config()