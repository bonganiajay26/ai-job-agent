"""Abstract base class for all agents."""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

from loguru import logger


class BaseAgent(ABC):
    """
    Every agent inherits from this class and must implement `run()`.
    Provides structured logging, timing, and error boundary.
    """

    name: str = "BaseAgent"

    def __init__(self) -> None:
        self.logger = logger.bind(agent=self.name)

    @abstractmethod
    async def run(self, *args: Any, **kwargs: Any) -> Any:
        """Execute the agent's primary task."""

    async def execute(self, *args: Any, **kwargs: Any) -> Any:
        """Wrapper that logs timing and catches top-level errors."""
        start = time.perf_counter()
        self.logger.info(f"{self.name} started")
        try:
            result = await self.run(*args, **kwargs)
            elapsed = time.perf_counter() - start
            self.logger.info(f"{self.name} finished in {elapsed:.2f}s")
            return result
        except Exception as exc:
            self.logger.exception(f"{self.name} failed: {exc}")
            raise
