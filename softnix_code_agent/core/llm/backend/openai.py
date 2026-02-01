from __future__ import annotations

from collections.abc import AsyncGenerator
import json
import os
import types
from typing import TYPE_CHECKING, Any, NamedTuple

import openai

from softnix_code_agent.core.llm.exceptions import BackendErrorBuilder
from softnix_code_agent.core.types import (
    AvailableTool,
    Content,
    FunctionCall,
    LLMChunk,
    LLMMessage,
    LLMUsage,
    Role,
    StrToolChoice,
    ToolCall,
)

if TYPE_CHECKING:
    from softnix_code_agent.core.config import ModelConfig, ProviderConfig


class ParsedContent(NamedTuple):
    content: Content
    reasoning_content: Content | None


class OpenAIMapper:
    def prepare_message(self, msg: LLMMessage) -> dict[str, Any]:
        match msg.role:
            case Role.system:
                return {"role": "system", "content": msg.content or ""}
            case Role.user:
                return {"role": "user", "content": msg.content}
            case Role.assistant:
                result: dict[str, Any] = {"role": "assistant"}
                
                # Handle content
                if msg.content:
                    result["content"] = msg.content
                
                # Handle reasoning content (if present, add as a separate field or prefix)
                if msg.reasoning_content:
                    # OpenAI doesn't have native reasoning_content field
                    # So we prepend it to the main content if there's no separate content
                    if not msg.content:
                        result["content"] = msg.reasoning_content
                
                # Handle tool calls
                if msg.tool_calls:
                    result["tool_calls"] = [
                        {
                            "id": tc.id,
                            "type": tc.type or "function",
                            "function": {
                                "name": tc.function.name or "",
                                "arguments": tc.function.arguments or "",
                            },
                        }
                        for tc in msg.tool_calls
                    ]
                
                return result
            case Role.tool:
                return {
                    "role": "tool",
                    "content": msg.content or "",
                    "tool_call_id": msg.tool_call_id or "",
                    "name": msg.name or "",
                }

    def prepare_tool(self, tool: AvailableTool) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool.function.name,
                "description": tool.function.description,
                "parameters": tool.function.parameters,
            },
        }

    def prepare_tool_choice(
        self, tool_choice: StrToolChoice | AvailableTool
    ) -> str | dict[str, Any]:
        if isinstance(tool_choice, str):
            return tool_choice
        
        return {
            "type": "function",
            "function": {"name": tool_choice.function.name},
        }

    def parse_content(self, content: str | list[dict[str, Any]] | None) -> ParsedContent:
        if content is None:
            return ParsedContent(content="", reasoning_content=None)
        
        if isinstance(content, str):
            return ParsedContent(content=content, reasoning_content=None)
        
        # Handle complex content types if needed
        concat_content = ""
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                concat_content += item.get("text", "")
        
        return ParsedContent(content=concat_content, reasoning_content=None)

    def parse_tool_calls(
        self, tool_calls: list[dict[str, Any]] | None
    ) -> list[ToolCall] | None:
        if not tool_calls:
            return None
        
        result = []
        for idx, tool_call in enumerate(tool_calls):
            function_data = tool_call.get("function", {})
            result.append(
                ToolCall(
                    id=tool_call.get("id", f"call_{idx}"),
                    function=FunctionCall(
                        name=function_data.get("name", ""),
                        arguments=function_data.get("arguments", ""),
                    ),
                    index=idx,
                )
            )
        
        return result


class OpenAIBackend:
    """OpenAI-compatible backend supporting any provider with OpenAI API format."""

    def __init__(self, provider: ProviderConfig, timeout: float = 720.0) -> None:
        self._client: openai.AsyncOpenAI | None = None
        self._provider = provider
        self._mapper = OpenAIMapper()
        self._api_key = (
            os.getenv(self._provider.api_key_env_var)
            if self._provider.api_key_env_var
            else None
        )
        self._timeout = timeout

    async def __aenter__(self) -> OpenAIBackend:
        base_url = self._provider.api_base if self._provider.api_base else None
        self._client = openai.AsyncOpenAI(
            api_key=self._api_key,
            base_url=base_url,
            timeout=self._timeout,
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        if self._client is not None:
            await self._client.close()

    def _get_client(self) -> openai.AsyncOpenAI:
        if self._client is None:
            base_url = self._provider.api_base if self._provider.api_base else None
            self._client = openai.AsyncOpenAI(
                api_key=self._api_key,
                base_url=base_url,
                timeout=self._timeout,
            )
        return self._client

    async def complete(
        self,
        *,
        model: ModelConfig,
        messages: list[LLMMessage],
        temperature: float,
        tools: list[AvailableTool] | None,
        max_tokens: int | None,
        tool_choice: StrToolChoice | AvailableTool | None,
        extra_headers: dict[str, str] | None,
    ) -> LLMChunk:
        try:
            # Build request parameters
            params: dict[str, Any] = {
                "model": model.name,
                "messages": [self._mapper.prepare_message(msg) for msg in messages],
                "temperature": temperature,
                "stream": False,
            }
            
            if tools:
                params["tools"] = [self._mapper.prepare_tool(tool) for tool in tools]
            
            if tool_choice:
                params["tool_choice"] = self._mapper.prepare_tool_choice(tool_choice)
            
            if max_tokens is not None:
                params["max_tokens"] = max_tokens
            
            if extra_headers:
                params["extra_headers"] = extra_headers

            # Make API call
            response = await self._get_client().chat.completions.create(**params)
            
            choice = response.choices[0]
            message = choice.message
            
            # Parse content
            parsed = self._mapper.parse_content(message.content)
            
            # Build result
            return LLMChunk(
                message=LLMMessage(
                    role=Role.assistant,
                    content=parsed.content,
                    reasoning_content=parsed.reasoning_content,
                    tool_calls=self._mapper.parse_tool_calls(
                        message.tool_calls if hasattr(message, "tool_calls") else None
                    ),
                ),
                usage=LLMUsage(
                    prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                    completion_tokens=response.usage.completion_tokens if response.usage else 0,
                ),
            )

        except openai.APIError as e:
            raise BackendErrorBuilder.build_http_error(
                provider=self._provider.name,
                endpoint=self._provider.api_base or "https://api.openai.com",
                response=None,
                headers=e.headers or {},
                model=model.name,
                messages=messages,
                temperature=temperature,
                has_tools=bool(tools),
                tool_choice=tool_choice,
            ) from e

    async def complete_streaming(
        self,
        *,
        model: ModelConfig,
        messages: list[LLMMessage],
        temperature: float,
        tools: list[AvailableTool] | None,
        max_tokens: int | None,
        tool_choice: StrToolChoice | AvailableTool | None,
        extra_headers: dict[str, str] | None,
    ) -> AsyncGenerator[LLMChunk, None]:
        try:
            # Build request parameters
            params: dict[str, Any] = {
                "model": model.name,
                "messages": [self._mapper.prepare_message(msg) for msg in messages],
                "temperature": temperature,
                "stream": True,
            }
            
            if tools:
                params["tools"] = [self._mapper.prepare_tool(tool) for tool in tools]
            
            if tool_choice:
                params["tool_choice"] = self._mapper.prepare_tool_choice(tool_choice)
            
            if max_tokens is not None:
                params["max_tokens"] = max_tokens
            
            if extra_headers:
                params["extra_headers"] = extra_headers

            # Make streaming API call
            stream = await self._get_client().chat.completions.create(**params)
            
            async for chunk in stream:
                if not chunk.choices:
                    continue
                
                delta = chunk.choices[0].delta
                
                # Parse content
                content = ""
                reasoning_content = None
                
                if delta.content:
                    content = delta.content
                
                # Handle reasoning content if present (for DeepSeek, etc.)
                if hasattr(delta, "reasoning_content") and delta.reasoning_content:
                    reasoning_content = delta.reasoning_content
                
                # Parse tool calls
                tool_calls = None
                if hasattr(delta, "tool_calls") and delta.tool_calls:
                    tool_calls = self._mapper.parse_tool_calls(
                        [
                            {
                                "id": tc.id,
                                "function": {
                                    "name": tc.function.name if hasattr(tc.function, "name") else "",
                                    "arguments": tc.function.arguments if hasattr(tc.function, "arguments") else "",
                                },
                                "type": tc.type if hasattr(tc, "type") else "function",
                            }
                            for tc in delta.tool_calls
                        ]
                    )
                
                yield LLMChunk(
                    message=LLMMessage(
                        role=Role.assistant,
                        content=content,
                        reasoning_content=reasoning_content,
                        tool_calls=tool_calls,
                    ),
                    usage=LLMUsage(
                        prompt_tokens=chunk.usage.prompt_tokens if chunk.usage else 0,
                        completion_tokens=chunk.usage.completion_tokens if chunk.usage else 0,
                    ),
                )

        except openai.APIError as e:
            raise BackendErrorBuilder.build_http_error(
                provider=self._provider.name,
                endpoint=self._provider.api_base or "https://api.openai.com",
                response=None,
                headers=e.headers or {},
                model=model.name,
                messages=messages,
                temperature=temperature,
                has_tools=bool(tools),
                tool_choice=tool_choice,
            ) from e

    async def count_tokens(
        self,
        *,
        model: ModelConfig,
        messages: list[LLMMessage],
        temperature: float = 0.0,
        tools: list[AvailableTool] | None = None,
        tool_choice: StrToolChoice | AvailableTool | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> int:
        result = await self.complete(
            model=model,
            messages=messages,
            temperature=temperature,
            tools=tools,
            max_tokens=1,
            tool_choice=tool_choice,
            extra_headers=extra_headers,
        )
        if result.usage is None:
            raise ValueError("Missing usage in non streaming completion")

        return result.usage.prompt_tokens
