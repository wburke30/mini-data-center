from app.services.executors.mock_executor import MockNodeActionExecutor
from app.services.interfaces import NodeActionExecutor


_executor: NodeActionExecutor | None = None


def get_executor() -> NodeActionExecutor:
    global _executor
    if _executor is None:
        _executor = MockNodeActionExecutor()
    return _executor
