from fastapi import APIRouter, HTTPException, WebSocket
from pydantic import BaseModel
from typing import Dict, Any, List, Optional, Union
from app.engine.core import WorkflowEngine
from app.engine.execution import Runner
import asyncio

router = APIRouter()

# Global instances (in a real app, use dependency injection)
engine = WorkflowEngine()
runner = Runner()

class NodeConfig(BaseModel):
    name: str
    retries: int = 0

class CreateGraphRequest(BaseModel):
    nodes: List[Union[str, NodeConfig]]
    edges: Dict[str, Union[str, List[str]]] = {}
    conditional_edges: Dict[str, str] = {}
    entry_point: str
    error_handler: Optional[str] = None

class RunGraphRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any]

@router.post("/graph/create")
def create_graph(request: CreateGraphRequest):
    graph_id = engine.create_graph(request.dict())
    return {"graph_id": graph_id, "message": "Graph created successfully"}

@router.post("/graph/run")
async def run_graph(request: RunGraphRequest):
    graph = engine.get_graph(request.graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")
    
    run_id = runner.create_run(graph, request.initial_state)
    
    # Run essentially "blocking" for the HTTP request, but it's async so it won't block the server loop.
    # However, for long runs, we might want to return run_id immediately and let client poll.
    # The prompt says: "Output: final state + a simple execution log."
    # So we should wait for completion.
    
    await runner.execute_run(run_id)
    
    run = runner.get_run(run_id)
    return {
        "run_id": run_id,
        "final_state": run.state,
        "logs": run.logs.logs,
        "status": run.status
    }

@router.get("/graph/state/{run_id}")
def get_run_state(run_id: str):
    run = runner.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "run_id": run_id,
        "state": run.state,
        "status": run.status,
        "current_node": run.current_node
    }

@router.websocket("/ws/logs/{run_id}")
async def websocket_logs(websocket: WebSocket, run_id: str):
    await websocket.accept()
    run = runner.get_run(run_id)
    if not run:
        await websocket.close(code=1000, reason="Run not found")
        return

    try:
        # Stream logs
        # We need to make sure we don't miss past logs if we connect late?
        # For simplicity, send all existing logs then stream new ones.
        for log in run.logs.logs:
             await websocket.send_text(log)
             
        while run.status in ["pending", "running"]:
            if not run.queue.empty():
                msg = await run.queue.get()
                await websocket.send_text(msg)
            else:
                await asyncio.sleep(0.1)
                
        # Send any remaining logs
        while not run.queue.empty():
             msg = await run.queue.get()
             await websocket.send_text(msg)
             
        await websocket.send_text(f"Run finished with status: {run.status}")
        await websocket.close()
    except Exception as e:
        print(f"WebSocket error: {e}")
        # await websocket.close()

# Endpoint to list available nodes/conditions (helper)
@router.get("/registry/nodes")
def list_nodes():
    return list(engine.node_registry.keys())

@router.get("/registry/conditions")
def list_conditions():
    return list(engine.condition_registry.keys())

class ToolRegistration(BaseModel):
    name: str
    description: str
    code_type: str = "python_script" # or "http"
    code_content: str # Script or JSON config
    
@router.post("/tools/register")
def register_tool(tool_def: ToolRegistration):
    """
    Dynamically register a tool. 
    WARNING: For python_script, this uses exec(), which is unsafe for production.
    """
    from app.tools.registry import registry
    
    if tool_def.name in registry.list_tools():
         raise HTTPException(status_code=400, detail="Tool already exists")
    
    if tool_def.code_type == "python_script":
        # Create a dynamic function
        def dynamic_tool(*args, **kwargs):
            local_scope = {"args": args, "kwargs": kwargs, "result": None}
            # Wrap in try/except
            try:
                exec(tool_def.code_content, {}, local_scope)
                return local_scope.get("result")
            except Exception as e:
                return f"Error executing tool: {e}"
                
        registry.register(tool_def.name, dynamic_tool)
        return {"message": f"Tool {tool_def.name} registered"}
    
    elif tool_def.code_type == "http":
        # Simpler HTTP tool
        pass
        
    raise HTTPException(status_code=400, detail="Unsupported tool type")

@router.get("/graph/{graph_id}/history")
def get_graph_history(graph_id: str):
    from app.database import get_graph_runs
    runs = get_graph_runs(graph_id)
    return {"graph_id": graph_id, "runs": runs}
