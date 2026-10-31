import openai
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from app.providers.mock import ModelProvider, ModelResponse

load_dotenv()

class RealModelProvider(ModelProvider):
    """
    Integration with OpenAI models for real tool-calling.
    """
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.client = openai.OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.model_name = model_name or os.getenv("MODEL_NAME", "gpt-4o")

    async def generate(self, messages: List[Dict[str, str]], tools: List[Dict[str, Any]]) -> ModelResponse:
        # OpenAI expects tool definitions in a specific 'tools' format
        openai_tools = []
        for tool in tools:
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["input_schema"]
                }
            })

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            tools=openai_tools if openai_tools else None,
            tool_choice="auto"
        )

        message = response.choices[0].message

        # Parse tool calls
        tool_calls = []
        if message.tool_calls:
            for tc in message.tool_calls:
                import json
                tool_calls.append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": json.loads(tc.function.arguments)
                })

        return ModelResponse(
            text=message.content or "",
            tool_calls=tool_calls,
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens
            },
            stop_reason=response.choices[0].finish_reason
        )
