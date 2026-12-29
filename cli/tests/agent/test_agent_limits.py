from sidebyside.agent.limits import AgentBudget, AgentLimits


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_fresh_budget_can_continue() -> None:
    assert AgentBudget(AgentLimits()).stop_reason() is None


def test_stops_after_max_requests() -> None:
    budget = AgentBudget(AgentLimits(max_requests=3))
    for _ in range(2):
        budget.record_request()
    assert budget.stop_reason() is None
    budget.record_request()
    assert "3 requests" in budget.stop_reason()


def test_stops_when_cost_limit_reached() -> None:
    budget = AgentBudget(AgentLimits(max_cost_usd=0.05))
    budget.record_cost(0.03)
    assert budget.stop_reason() is None
    budget.record_cost(0.03)
    assert "cost" in budget.stop_reason()


def test_stops_when_time_is_up() -> None:
    clock = FakeClock()
    budget = AgentBudget(AgentLimits(max_seconds=120), clock=clock)
    clock.now += 119
    assert budget.stop_reason() is None
    clock.now += 1
    assert "120 seconds" in budget.stop_reason()