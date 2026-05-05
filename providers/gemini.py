from .base import BaseProvider


class GeminiProvider(BaseProvider):
    name = "gemini"
    label = "Google Gemini"
    models = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"]

    def generate(self, prompt: str, model: str, api_key: str) -> str:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model_obj = genai.GenerativeModel(model)
        response = model_obj.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                max_output_tokens=4096,
            ),
        )
        return response.text
