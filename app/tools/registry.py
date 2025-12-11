from typing import Callable, Dict, Any

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Callable] = {}

    def register(self, name: str, func: Callable):
        self._tools[name] = func

    def get_tool(self, name: str) -> Callable:
        return self._tools.get(name)
    
    def list_tools(self):
        return list(self._tools.keys())

# Global instance
registry = ToolRegistry()

def tool(name: str):
    """Decorator to register a tool."""
    def decorator(func):
        registry.register(name, func)
        return func
    return decorator
