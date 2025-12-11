from fastapi import FastAPI
from app.api.routes import router as graph_router
from app.bootstrap import register_all_workflows
from app.database import init_db

app = FastAPI(title="Agent Workflow Engine", version="1.0")

# Initialize DB
init_db()

# Register all nodes at startup
register_all_workflows()

app.include_router(graph_router)

@app.get("/")
def home():
    return {"message": "Welcome to the Agent Workflow Engine", "docs": "/docs"}
