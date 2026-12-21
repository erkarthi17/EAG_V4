class AgentRegistry:
    def __init__(self) -> None:
        self._agents = {}

    def register(self, agent: object) -> None:
        name = getattr(agent, "name")
        self._agents[name] = agent

    def get(self, name: str) -> object | None:
        return self._agents.get(name.upper())

    def names(self) -> list[str]:
        return sorted(self._agents)
