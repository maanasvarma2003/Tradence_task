from app.tools.registry import registry

def extract_functions(state):
    code = state.get("code", "")
    # Mock extraction
    functions = [line for line in code.split("\n") if line.strip().startswith("def ")]
    return {"functions": functions}

def check_complexity(state):
    calc_tool = registry.get_tool("calculate_complexity")
    code = state.get("code", "")
    score = calc_tool(code) if calc_tool else 5
    # Inverse logic: lower complexity is better, but let's say quality_score is 100 - complexity
    quality = max(0, 100 - score * 10)
    return {"complexity": score, "quality_score": quality}

def detect_issues(state):
    lint_tool = registry.get_tool("lint_code")
    code = state.get("code", "")
    issues = lint_tool(code) if lint_tool else []
    return {"issues": issues, "issue_count": len(issues)}

def suggest_improvements(state):
    # Mimic fixing the code
    code = state.get("code", "")
    # Simplistic 'fix': replace TODO with DONE and remove double spaces
    new_code = code.replace("TODO", "DONE").replace("todo", "done")
    new_code = new_code.replace("  ", " ") 
    
    # Artificially bump quality to prevent infinite loop
    current_quality = state.get("quality_score", 0)
    
    return {"code": new_code, "quality_score": current_quality + 10} 

def quality_gate(state) -> str:
    # If high quality and no issues, end
    if state.get("quality_score", 0) >= 80 and state.get("issue_count", 0) == 0:
        return None # End of graph
    return "suggest_improvements"
