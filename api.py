"""
Production FastAPI REST API for Nexus Agent with authentication and job management.
"""
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Security
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uuid
import asyncio
from datetime import datetime
from core.agent import NexusAgent
from config.settings import settings
import logging


logger = logging.getLogger(__name__)


# FastAPI app
app = FastAPI(
    title="Nexus Agent API",
    description="REST API for autonomous GUI agent control",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API Key authentication
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    """Verify API key for authentication."""
    if settings.api_key and api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return api_key


# Job storage (use Redis/database in production)
jobs: Dict[str, Dict[str, Any]] = {}


# Request/Response models
class TaskRequest(BaseModel):
    """Request to start a new agent task."""
    objective: str = Field(..., min_length=10, max_length=500)
    model_name: Optional[str] = Field(default="llava:7b")
    max_steps: Optional[int] = Field(default=20, ge=1, le=50)
    enable_guardrails: Optional[bool] = Field(default=True)
    enable_memory: Optional[bool] = Field(default=True)


class TaskResponse(BaseModel):
    """Response after task creation."""
    job_id: str
    status: str
    created_at: str
    objective: str


class JobStatus(BaseModel):
    """Job status response."""
    job_id: str
    status: str  # pending, running, completed, failed
    progress: int  # 0-100
    current_step: int
    total_steps: int
    execution_log: List[Dict[str, Any]]
    metrics: Optional[Dict[str, Any]]
    error: Optional[str]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    ollama_connected: bool
    active_jobs: int


# Background task runner
async def run_agent_task(job_id: str, task: TaskRequest):
    """Run agent task in background."""
    try:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["started_at"] = datetime.now().isoformat()
        
        agent = NexusAgent(
            objective=task.objective,
            model_name=task.model_name,
            enable_guardrails=task.enable_guardrails,
            enable_memory=task.enable_memory
        )
        
        execution_log = []
        
        async for update in agent.run(max_steps=task.max_steps):
            execution_log.append(update)
            
            # Update job state
            jobs[job_id]["current_step"] = update.get("step", 0)
            jobs[job_id]["execution_log"] = execution_log
            jobs[job_id]["progress"] = int(
                (update.get("step", 0) / task.max_steps) * 100
            )
            
            if update.get("status") == "finished":
                jobs[job_id]["status"] = "completed"
                jobs[job_id]["metrics"] = update.get("metrics")
                break
            
            if update.get("status") == "error":
                jobs[job_id]["status"] = "failed"
                jobs[job_id]["error"] = update.get("error")
                break
        
        jobs[job_id]["completed_at"] = datetime.now().isoformat()
        
    except Exception as e:
        logger.exception(f"Job {job_id} failed")
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)


# API Endpoints

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint."""
    return {
        "message": "Nexus Agent API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    import httpx
    
    ollama_connected = False
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.ollama_url}/api/tags",
                timeout=2
            )
            ollama_connected = response.status_code == 200
    except:
        pass
    
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        ollama_connected=ollama_connected,
        active_jobs=len([j for j in jobs.values() if j["status"] == "running"])
    )


@app.post("/tasks", response_model=TaskResponse)
async def create_task(
    task: TaskRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key)
):
    """Create a new agent task."""
    job_id = str(uuid.uuid4())
    
    jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "objective": task.objective,
        "created_at": datetime.now().isoformat(),
        "current_step": 0,
        "total_steps": task.max_steps,
        "execution_log": [],
        "progress": 0,
        "metrics": None,
        "error": None
    }
    
    # Add background task
    background_tasks.add_task(run_agent_task, job_id, task)
    
    logger.info(f"Created task {job_id}: {task.objective}")
    
    return TaskResponse(
        job_id=job_id,
        status="pending",
        created_at=jobs[job_id]["created_at"],
        objective=task.objective
    )


@app.get("/tasks/{job_id}", response_model=JobStatus)
async def get_task_status(
    job_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Get status of a specific task."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    return JobStatus(
        job_id=job_id,
        status=job["status"],
        progress=job["progress"],
        current_step=job["current_step"],
        total_steps=job["total_steps"],
        execution_log=job["execution_log"],
        metrics=job.get("metrics"),
        error=job.get("error")
    )


@app.get("/tasks", response_model=List[TaskResponse])
async def list_tasks(
    status: Optional[str] = None,
    limit: int = 10,
    api_key: str = Depends(verify_api_key)
):
    """List all tasks with optional status filter."""
    filtered_jobs = jobs.values()
    
    if status:
        filtered_jobs = [j for j in filtered_jobs if j["status"] == status]
    
    sorted_jobs = sorted(
        filtered_jobs,
        key=lambda x: x["created_at"],
        reverse=True
    )[:limit]
    
    return [
        TaskResponse(
            job_id=j["job_id"],
            status=j["status"],
            created_at=j["created_at"],
            objective=j["objective"]
        )
        for j in sorted_jobs
    ]


@app.delete("/tasks/{job_id}")
async def delete_task(
    job_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Delete a task."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    del jobs[job_id]
    logger.info(f"Deleted task {job_id}")
    
    return {"message": "Task deleted", "job_id": job_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower()
    )
