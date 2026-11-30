import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class OpenRouterGenerator:

    def __init__(self, model_name="openrouter/free"):
        self.model_name = model_name

        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise ValueError("OPENROUTER_API_KEY is missing from .env")

        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )

    def generate(self, prompt, max_retries=1):

        for attempt in range(max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                    temperature=0.2,
                )

                answer = response.choices[0].message.content

                if not answer:
                    raise RuntimeError("OpenRouter returned an empty response.")

                return answer

            except Exception as e:
                print(f"OpenRouter generation error: {e}")

                if attempt == max_retries:
                    raise