from .base import BaseProvider


class OpenAIProvider(BaseProvider):
    name = "openai"
    label = "OpenAI ChatGPT"
    models = ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]

    def generate(self, prompt: str, model: str, api_key: str) -> str:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=4096,
        )
        return response.choices[0].message.content
