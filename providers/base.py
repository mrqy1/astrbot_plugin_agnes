from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class GenerateResult:
    success: bool
    data: bytes | str | None
    content_type: str
    error: str | None = None


class BaseProvider(ABC):
    @abstractmethod
    async def generate(self, **kwargs) -> GenerateResult: ...
