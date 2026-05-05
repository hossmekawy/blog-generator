from abc import ABC, abstractmethod


class BaseProvider(ABC):
    name: str = "base"
    label: str = "Base Provider"
    models: list = []

    @abstractmethod
    def generate(self, prompt: str, model: str, api_key: str) -> str:
        """Send prompt to the AI model and return raw text response."""

    def test_key(self, api_key: str, model: str) -> tuple[bool, str]:
        """
        Validate an API key with a lightweight request.
        Returns (success: bool, message: str).
        """
        try:
            result = self.generate("Say the word OK and nothing else.", model, api_key)
            return True, f"Key valid — model responded: {result[:80]}"
        except Exception as exc:
            return False, str(exc)
