@echo off
echo Starting Agent Workflow Engine...
py -m uvicorn app.main:app --reload
pause
