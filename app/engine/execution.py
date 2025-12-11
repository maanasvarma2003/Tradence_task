import uuid
import asyncio
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from .core import Graph, NodeFunction
from app.database import save_run, load_run

class ExecutionLog:
    def __init__(self):
        self.logs: List[str] = []
        
    def add(self, message: str):
        timestamp = datetime.now().isoformat()
        self.logs.append(f"[{timestamp}] {message}")

class WorkflowRun:
    def __init__(self, graph: Graph, initial_state: Dict[str, Any], run_id: str = None):
        self.run_id = run_id or str(uuid.uuid4())
        self.graph = graph
        self.state = initial_state
        self.logs = ExecutionLog()
        self.status = "pending" # pending, running, completed, failed
        self.current_nodes: List[str] = [graph.entry_point] if graph.entry_point else [] # Support list for parallel
        self.queue = asyncio.Queue() # For streaming logs
        
    async def log(self, message: str):
        self.logs.add(message)
        await self.queue.put(message)

class Runner:
    def __init__(self):
        self.runs: Dict[str, WorkflowRun] = {}

    def create_run(self, graph: Graph, initial_state: Dict[str, Any]) -> str:
        run = WorkflowRun(graph, initial_state)
        # Create initial record in DB
        graph_id = run.graph.id if run.graph.id else "unknown"
        save_run(run.run_id, graph_id, run.state, run.status, run.logs.logs) 
        self.runs[run.run_id] = run
        return run.run_id

    def get_run(self, run_id: str) -> Optional[WorkflowRun]:
        if run_id in self.runs:
            return self.runs[run_id]
        
        # Try load from DB
        data = load_run(run_id)
        if data:
            # We need the graph to properly reconstruct. 
            # This is a limitation: we need to know WHICH graph it was.
            # We persisted graph_id in runs table.
            from app.api.routes import engine # Recursive import issue potential?
            # Ideally Runner shouldn't depend on global engine.
            # Assume we can just return data for viewing state, but resuming might be hard without re-loading graph.
            # For now, just return what memory has. Restoring from DB for resumption is advanced.
            pass
        return None

    async def _execute_node(self, run: WorkflowRun, node_name: str) -> Dict[str, Any]:
        node_func = run.graph.nodes.get(node_name)
        if not node_func:
            raise Exception(f"Node {node_name} not found")
        
        retries = run.graph.retry_policy.get(node_name, 0)
        attempt = 0
        last_error = None
        
        while attempt <= retries:
            try:
                if attempt > 0:
                    await run.log(f"Retrying node {node_name} (Attempt {attempt+1}/{retries+1})")
                
                if asyncio.iscoroutinefunction(node_func):
                    return await node_func(run.state.copy()) # Pass copy to avoid premature mutation in parallel
                else:
                    loop = asyncio.get_running_loop()
                    return await loop.run_in_executor(None, node_func, run.state.copy())
            except Exception as e:
                last_error = e
                attempt += 1
                await asyncio.sleep(0.5 * attempt) # Backoff
        
        raise last_error

    async def execute_run(self, run_id: str):
        run = self.get_run(run_id)
        if not run:
            return
        
        run.status = "running"
        await run.log(f"Starting run {run_id} with entry point(s) {run.current_nodes}")
        
        # Save graph ID reference if possible, but here we just update status
        save_run(run.run_id, "active_graph", run.state, run.status, run.logs.logs)

        try:
            while run.current_nodes:
                current_nodes = run.current_nodes
                await run.log(f"Executing step with nodes: {current_nodes}")
                
                # Execute all current nodes in parallel
                tasks = [self._execute_node(run, node) for node in current_nodes]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                next_nodes_acc = []
                state_updates = {}
                failed = False
                
                for i, result in enumerate(results):
                    node_name = current_nodes[i]
                    
                    if isinstance(result, Exception):
                        await run.log(f"Error in node {node_name}: {result}")
                        
                        # Check for Error Handler
                        if run.graph.error_handler:
                            await run.log(f"Routing to error handler: {run.graph.error_handler}")
                            next_nodes_acc = [run.graph.error_handler]
                            failed = False # Recovered
                            run.state["error"] = str(result)
                            break # Jump to error handler immediately? Or finish others?
                            # Decision: Abort parallel batch and jump to error handler.
                        else:
                            failed = True
                    else:
                        state_updates.update(result)
                        # Determine next
                        next_dest = run.graph.get_next_node(node_name, run.state) # Use current state for decision? Or new?
                        # Decisions usually based on NEW state. But we haven't applied it yet.
                        # Apply local update for decision or pass combined? 
                        # Let's apply combined state after all finish. 
                        # But get_next_node needs state.
                        # We'll use (Run State + Result State)
                        temp_state = run.state.copy()
                        temp_state.update(result)
                        
                        next_dest = run.graph.get_next_node(node_name, temp_state)
                        
                        if next_dest:
                            if isinstance(next_dest, list):
                                next_nodes_acc.extend(next_dest)
                            else:
                                next_nodes_acc.append(next_dest)
                
                if failed:
                    run.status = "failed"
                    break
                
                # Update State
                run.state.update(state_updates)
                
                # Remove duplicates in next nodes to avoid redundant execution
                run.current_nodes = list(set(next_nodes_acc))
                
                await run.log(f"Step completed. Next nodes: {run.current_nodes}")
                
            if run.status != "failed":
                run.status = "completed"
                
        except Exception as e:
            await run.log(f"Critical Execution Failure: {str(e)}")
            run.status = "failed"
            
        # Final Save
        save_run(run.run_id, "completed_graph", run.state, run.status, run.logs.logs)


