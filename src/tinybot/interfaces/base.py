"""Abstract base class for TinyBot interfaces."""

from abc import ABC, abstractmethod

from tinybot.agent import TinyBotAgent


class BaseInterface(ABC):
    """Base class for all TinyBot interfaces.

    Args:
        agent: The TinyBot agent instance to interact with.
    """

    def __init__(self, agent: TinyBotAgent) -> None:
        self.agent = agent

    @abstractmethod
    async def run(self) -> None:
        """Run the interface event loop."""
        ...
