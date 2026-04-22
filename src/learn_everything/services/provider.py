from typing import Protocol


class ChatProvider(Protocol):
    def generate_markdown(self, prompt: str) -> str: ...


class OpenAIProvider:
    def __init__(self, model: str) -> None:
        from openai import OpenAI

        self._model = model
        self._client = OpenAI()

    def generate_markdown(self, prompt: str) -> str:
        response = self._client.responses.create(
            model=self._model,
            input=prompt,
        )
        return response.output_text


class FakeProvider:
    def __init__(self, content: str) -> None:
        self._content = content

    def generate_markdown(self, prompt: str) -> str:
        return self._content
