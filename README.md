# Agent Workflow Engine

A simplified graph-based workflow engine for building agentic workflows, inspired by LangGraph.

## Features
- **Nodes**: Python functions that modify a shared state.
- **Edges**: Connect nodes sequentially.
- **Conditional Branching**: Dynamic routing based on state.
- **Looping**: Run nodes repeatedly until conditions are met.
- **Tools**: Simple registry for helper functions.
- **API**: FastAPI endpoints to create, run, and monitor workflows.
- **Logging**: WebSocket streaming of execution steps.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the server:
   ```bash
   uvicorn app.main:app --reload
   ```

## Usage

### 1. Create a Workflow
Send a POST request to `/graph/create` with the graph definition.

#### Option A: Code Review Agent
```json
{
  "nodes": ["extract_functions", "check_complexity", "detect_issues", "suggest_improvements"],
  "edges": {
    "extract_functions": "check_complexity",
    "check_complexity": "detect_issues",
    "suggest_improvements": "extract_functions"
  },
  "conditional_edges": {
    "detect_issues": "code_quality_gate"
  },
  "entry_point": "extract_functions"
}
```

#### Option B: Summarization Pipeline
```json
{
  "nodes": ["split_text", "generate_summaries", "merge_summaries", "refine_summary"],
  "edges": {
    "split_text": "generate_summaries",
    "generate_summaries": "merge_summaries",
    "merge_summaries": "refine_summary"
  },
  "conditional_edges": {
    "refine_summary": "summary_length_gate"
  },
  "entry_point": "split_text"
}
```

#### Option C: Data Quality Pipeline
```json
{
  "nodes": ["profile_data", "identify_anomalies", "generate_rules", "apply_rules"],
  "edges": {
    "profile_data": "identify_anomalies",
    "identify_anomalies": "generate_rules",
    "generate_rules": "apply_rules"
  },
  "conditional_edges": {
    "apply_rules": "anomaly_gate"
  },
  "entry_point": "profile_data"
}
```

### 2. Run a Workflow
Send a POST request to `/graph/run`.

**Example Payload for Code Review:**
```json
{
  "graph_id": "<YOUR_GRAPH_ID>",
  "initial_state": {
    "code": "def hello():\n    print('world')\n    # TODO: fix this"
  }
}
```

**Example Payload for Summarization:**
```json
{
  "graph_id": "<YOUR_GRAPH_ID>",
  "initial_state": {
    "text": "This is a very long text that needs to be summarized because it is too wordy and we want it short. "
  }
}
```

### 3. Monitor Execution
- **Get State**: `GET /graph/state/{run_id}`
- **Stream Logs**: WebSocket at `/ws/logs/{run_id}`

## Project Structure
- `app/engine`: Core graph and execution logic.
- `app/workflows`: Definitions of the sample workflow nodes and logic.
- `app/tools`: Registry for helper tools.
- `app/api`: FastAPI routes.

## Future Improvements
- **Persistent Storage**: Use SQLite or PostgreSQL to persist graph definitions and run history.
- **Async Nodes**: Fully support `async def` nodes for non-blocking I/O operations.
- **Complex Branching**: Support multi-path branching and joining (parallel execution).
- **Error Handling**: specialized error nodes or retry policies.
- **Dynamic Tool Loading**: Allow registering tools via API instead of pre-coding them.

