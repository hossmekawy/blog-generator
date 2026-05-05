from .gemini import GeminiProvider
from .openai_provider import OpenAIProvider
from .claude import ClaudeProvider

PROVIDER_REGISTRY = {
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
    "claude": ClaudeProvider,
}


def get_provider(name: str):
    cls = PROVIDER_REGISTRY.get(name)
    if not cls:
        raise ValueError(f"Unknown AI provider: {name}")
    return cls()
