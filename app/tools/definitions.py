from .registry import tool

@tool("calculate_complexity")
def calculate_complexity(code_snippet: str) -> int:
    # Mock complexity calculation
    return len(code_snippet.split()) // 5

@tool("lint_code")
def lint_code(code_snippet: str) -> list:
    # Mock linting
    if "todo" in code_snippet.lower():
        return ["Found TODO"]
    return []
