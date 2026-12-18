
from google import genai
from google.genai import errors, types

from backend.core.config import settings
from backend.rag.llm_provider import LLMProvider


class GeminiProvider(LLMProvider):
    """Gemini implementation of the LLM provider interface."""

    def __init__(self):
        api_key = settings.google_api_key.get_secret_value()

        self.client = genai.Client(api_key=api_key)
        self.model_name = settings.gemini_model

    def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        max_output_tokens: int = 2048,
    ) -> str:
        """Generate a response using the Gemini API."""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        if not 0 <= temperature <= 2:
            raise ValueError("Temperature must be between 0 and 2.")

        if max_output_tokens <= 0:
            raise ValueError("Maximum output tokens must be positive.")

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                ),
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")

            return response.text.strip()

        except errors.APIError as exc:
            raise RuntimeError(
                f"Gemini API request failed: {exc.message}"
            ) from exc
