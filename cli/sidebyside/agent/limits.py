import time
from collections.abc import Callable

from pydantic import BaseModel


class AgentLimits(BaseModel):
    max_requests: int = 20
    max_seconds: float = 120.0
    max_cost_usd: float = 0.10


class AgentBudget:
    def __init__(self, limits: AgentLimits, clock: Callable[[], float] = time.monotonic) -> None:
        self.limits = limits
        self.clock = clock
        self.started_at = clock()
        self.requests_sent = 0
        self.cost_usd = 0.0

    def record_request(self) -> None:
        self.requests_sent += 1

    def record_cost(self, usd: float) -> None:
        self.cost_usd += usd

    def seconds_used(self) -> float:
        return self.clock() - self.started_at

    def stop_reason(self) -> str | None:
        if self.requests_sent >= self.limits.max_requests:
            return f"Reached the limit of {self.limits.max_requests} requests"
        if self.seconds_used() >= self.limits.max_seconds:
            return f"Reached the time limit of {self.limits.max_seconds:g} seconds"
        if self.cost_usd >= self.limits.max_cost_usd:
            return f"Reached the cost limit of ${self.limits.max_cost_usd:.2f}"
        return None