from .base import BaseProvider


class ClaudeProvider(BaseProvider):
    name = "claude"
    label = "Anthropic Claude"
    models = ["claude-haiku-4-5", "claude-sonnet-4-6", "claude-opus-4-7"]

    def generate(self, prompt: str, model: str, api_key: str) -> str:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
