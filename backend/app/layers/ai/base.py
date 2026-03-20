from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class AIBase(ABC):
    @abstractmethod
    async def run(self, raw_documents: List[Any], request: Any) -> Dict[str, Any]:
        raise NotImplementedError

