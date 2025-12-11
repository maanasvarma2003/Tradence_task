import asyncio
import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

from app.engine.core import WorkflowEngine
from app.engine.execution import Runner
from app.bootstrap import register_all_workflows

async def main():
    print("--- Verifying Agent Workflow Engine ---")
    
    # 1. Initialize
    engine = WorkflowEngine()
    
    # 2. Register Nodes/Conditions (Simulate bootstrap)
    # The bootstrap uses 'engine' from 'app.api.routes'.
    # We should use the SAME engine instance or manually register.
    # To be safe and test components, let's manually register using the bootstrap function logic
    # BUT bootstrap imports 'engine' from routes. So we can just import that engine.
    
    from app.api.routes import engine as global_engine
    # Bootstrap likely registers to 'global_engine'
    register_all_workflows()
    
    print("Nodes registered:", len(global_engine.node_registry))
    print("Conditions registered:", len(global_engine.condition_registry))
    
    if len(global_engine.node_registry) == 0:
        print("ERROR: No nodes registered!")
        return

    # 3. Create a Graph (Code Review)
    graph_def = {
        "nodes": ["extract_functions", "check_complexity", "detect_issues", "suggest_improvements"],
        "edges": {
            "extract_functions": "check_complexity",
            "check_complexity": "detect_issues",
            "suggest_improvements": "extract_functions" # Loop back to re-evaluate?
            # Wait, the logic in code_review.py suggests:
            # check -> detect -> gate -> (suggest or end)
            # If suggest -> loop back?
            # Let's say suggest -> check_complexity (to see if complexity dropped)
        },
        "conditional_edges": {
            "detect_issues": "code_quality_gate"
        },
        "entry_point": "extract_functions"
    }
    
    # Since we defined 'suggest_improvements' needs to go somewhere, let's add edge
    # The 'quality_gate' return 'suggest_improvements' or None.
    # If it returns 'suggest_improvements', we go there.
    # After 'suggest_improvements', we should go back to verifying.
    # app/workflows/code_review.py: suggest_improvements returns generic cleanup.
    
    graph_def["edges"]["suggest_improvements"] = "check_complexity" 
    
    print("\nCreating Graph...")
    try:
        graph_id = global_engine.create_graph(graph_def)
        print(f"Graph created: {graph_id}")
    except Exception as e:
        print(f"ERROR creating graph: {e}")
        return

    # 4. Run Graph
    print("\nRunning Graph...")
    runner = Runner()
    initial_state = {
        "code": "def foo():\n  print('hello')\n  # TODO: fix this\n  return True"
    }
    
    run_id = runner.create_run(global_engine.get_graph(graph_id), initial_state)
    
    await runner.execute_run(run_id)
    
    run = runner.get_run(run_id)
    print(f"\nRun Status: {run.status}")
    print("Logs:")
    for log in run.logs.logs:
        print(log)
    
    print("\nFinal State:")
    print(run.state)
    
    if run.status == "completed":
        print("\nSUCCESS: System Verified!")
    else:
        print("\nFAILURE: Run did not complete successfully.")

if __name__ == "__main__":
    asyncio.run(main())
