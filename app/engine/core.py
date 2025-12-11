from typing import Dict, Any, Callable, List, Optional, Union
from pydantic import BaseModel
import inspect
import logging
from app.database import save_graph, load_graph_def

logger = logging.getLogger(__name__)

class WorkflowState(BaseModel):
    # Base class for state, or we can just use dict
    pass

class NodeResult(BaseModel):
    state_update: Dict[str, Any]
    next_node: Optional[str] = None # For dynamic routing from within node

# Type alias for a node function: takes generic state (dict), returns dict (updates)
NodeFunction = Callable[[Dict[str, Any]], Dict[str, Any]]

class Graph:
    def __init__(self):
        self.id: Optional[str] = None # Set by engine
        self.nodes: Dict[str, NodeFunction] = {}
        # Edges can now be one-to-one OR one-to-many (list of next nodes for parallel execution)
        self.edges: Dict[str, Union[str, List[str]]] = {} 
        self.conditional_edges: Dict[str, Callable[[Dict[str, Any]], str]] = {}
        self.entry_point: Optional[str] = None
        self.retry_policy: Dict[str, int] = {} # node_name -> max_retries
        # Optional error handler node for global graph errors
        self.error_handler: Optional[str] = None 

    def add_node(self, name: str, func: NodeFunction, retries: int = 0):
        self.nodes[name] = func
        if retries > 0:
            self.retry_policy[name] = retries

    def add_edge(self, from_node: str, to_node: Union[str, List[str]]):
        self.edges[from_node] = to_node

    def set_entry_point(self, node_name: str):
        self.entry_point = node_name

    def set_conditional_edge(self, from_node: str, condition_func: Callable[[Dict[str, Any]], str]):
        """
        condition_func takes state and returns the name of the next node.
        """
        self.conditional_edges[from_node] = condition_func

    def get_next_node(self, current_node: str, state: Dict[str, Any]) -> Union[None, str, List[str]]:
        # Check conditional edges first (dynamic routing usually implies single path)
        if current_node in self.conditional_edges:
            return self.conditional_edges[current_node](state)
        
        # Check static edges
        if current_node in self.edges:
            return self.edges[current_node]
            
        return None

class WorkflowEngine:
    def __init__(self):
        self._loaded_graphs: Dict[str, Graph] = {} # Cache
        self.node_registry: Dict[str, NodeFunction] = {}
        self.condition_registry: Dict[str, Callable[[Dict[str, Any]], str]] = {}

    def register_node(self, name: str, func: NodeFunction):
        self.node_registry[name] = func

    def register_condition(self, name: str, func: Callable[[Dict[str, Any]], str]):
        self.condition_registry[name] = func

    def _build_graph_from_def(self, graph_def: Dict[str, Any]) -> Graph:
        graph = Graph()
        
        nodes = graph_def.get("nodes", [])
        # 'nodes' can be list of strings OR dicts with config (like retry)
        # Assuming list of strings for backward compat, or dict for advanced.
        # Let's support: {"nodes": [{"name": "foo", "retries": 3}, "bar"]}
        
        for node_item in nodes:
            node_name = node_item
            retries = 0
            
            if isinstance(node_item, dict):
                node_name = node_item.get("name")
                retries = node_item.get("retries", 0)
            
            if node_name in self.node_registry:
                graph.add_node(node_name, self.node_registry[node_name], retries=retries)
            else:
                logger.warning(f"Node {node_name} not found in registry")

        edges = graph_def.get("edges", {})
        for src, dst in edges.items():
            graph.add_edge(src, dst)
            
        conditional_edges = graph_def.get("conditional_edges", {})
        for src, condition_name in conditional_edges.items():
            if condition_name in self.condition_registry:
                graph.set_conditional_edge(src, self.condition_registry[condition_name])
            else:
                 logger.warning(f"Condition {condition_name} not found in registry")
            
        graph.set_entry_point(graph_def.get("entry_point"))
        
        # Set global error handler if specified
        if "error_handler" in graph_def:
            graph.error_handler = graph_def["error_handler"]
        
        return graph

    def create_graph(self, graph_def: Dict[str, Any]) -> str:
        """
        Creates, caches and persists a graph.
        """
        import uuid
        graph_id = str(uuid.uuid4())
        
        # Validate/Build
        graph = self._build_graph_from_def(graph_def)
        graph.id = graph_id
        
        # Cache
        self._loaded_graphs[graph_id] = graph
        
        # Persist
        save_graph(graph_id, graph_def)
        
        return graph_id

    def get_graph(self, graph_id: str) -> Optional[Graph]:
        if graph_id in self._loaded_graphs:
            return self._loaded_graphs[graph_id]
        
        # Try load from DB
        graph_def = load_graph_def(graph_id)
        if graph_def:
            graph = self._build_graph_from_def(graph_def)
            self._loaded_graphs[graph_id] = graph
            return graph
            
        return None
