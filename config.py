"""
Loads backend configuration from environment variables (and a local .env
file, if python-dotenv is installed and a .env exists next to this file).
"""

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional — env vars set another way still work


@dataclass
class Config:
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    # "openrouter/free" is OpenRouter's auto-router — it picks a working
    # free-tier model for you, since specific :free model IDs rotate often.
    # Override with a specific model id if you want, e.g. via .env:
    #   OPENROUTER_MODEL=some-provider/some-model:free
    # Check https://openrouter.ai/models?max_price=0 for current free IDs.
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "openrouter/free")

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")


CONFIG = Config()
