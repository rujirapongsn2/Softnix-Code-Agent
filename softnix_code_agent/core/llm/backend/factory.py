from __future__ import annotations

from softnix_code_agent.core.config import Backend
from softnix_code_agent.core.llm.backend.generic import GenericBackend
from softnix_code_agent.core.llm.backend.mistral import MistralBackend
from softnix_code_agent.core.llm.backend.openai import OpenAIBackend

BACKEND_FACTORY = {
    Backend.MISTRAL: MistralBackend,
    Backend.GENERIC: GenericBackend,
    Backend.OPENAI: OpenAIBackend,
}
