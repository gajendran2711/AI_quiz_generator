"""
Pluggable LLM backends. Both providers expose the same generate(prompt)
interface so the rest of the app doesn't care which one is in use.
"""

import requests


class ProviderError(Exception):
    """Raised for any backend / API failure, so main.py can show one
    clean error message instead of a raw traceback."""


class LLMProvider:
    name = "base"

    def generate(self, prompt: str) -> str:
        raise NotImplementedError


class OpenRouterProvider(LLMProvider):
    name = "openrouter"
    API_URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "openrouter/free"):
        if not api_key:
            raise ProviderError(
                "Missing OPENROUTER_API_KEY. Get a free key at "
                "https://openrouter.ai/keys and put it in your .env file."
            )
        self.api_key = api_key
        self.model = model

    def generate(self, prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a precise quiz-generation engine. "
                        "Respond with valid JSON only — no markdown fences, "
                        "no commentary before or after."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
        }
        try:
            resp = requests.post(self.API_URL, headers=headers, json=payload, timeout=60)
        except requests.RequestException as e:
            raise ProviderError(f"Could not reach OpenRouter: {e}") from e

        if resp.status_code != 200:
            raise ProviderError(f"OpenRouter error {resp.status_code}: {resp.text[:300]}")

        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Unexpected OpenRouter response shape: {data}") from e


class GeminiProvider(LLMProvider):
    name = "gemini"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        if not api_key:
            raise ProviderError(
                "Missing GEMINI_API_KEY. Get a free key at "
                "https://aistudio.google.com/apikey and put it in your .env file."
            )
        self.api_key = api_key
        self.model = model

    def generate(self, prompt: str) -> str:
        url = f"{self.BASE_URL}/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7},
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
        except requests.RequestException as e:
            raise ProviderError(f"Could not reach Gemini: {e}") from e

        if resp.status_code != 200:
            raise ProviderError(f"Gemini error {resp.status_code}: {resp.text[:300]}")

        data = resp.json()
        try:
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Unexpected Gemini response shape: {data}") from e


def get_provider(name: str, config) -> LLMProvider:
    name = name.lower()
    if name == "openrouter":
        return OpenRouterProvider(config.openrouter_api_key, config.openrouter_model)
    if name == "gemini":
        return GeminiProvider(config.gemini_api_key, config.gemini_model)
    raise ProviderError(f"Unknown backend: {name!r} (use 'openrouter' or 'gemini')")
