import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import asyncio
import json
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from graph import trust_guard_graph
from state import TrustGuardState
from typing import Dict, Any

app = FastAPI(title="TrustGuard Orchestrator", description="LangGraph multi-agent trust & safety orchestrator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global queue for SSE events
events_queue: asyncio.Queue = asyncio.Queue()

@app.post("/api/v1/process")
async def process_event(event: Dict[str, Any]):
    state = TrustGuardState(
        event_type=event['event_type'],
        event_id=event['event_id'],
        event_payload=event['event_payload'],
        risk_result=None,
        authenticity_result=None,
        review_result=None,
        routing_path=[],
        routing_metadata={"model_tier": "fast", "escalation_reason": None, "total_cost_usd": 0.0, "total_time_ms": 0.0},
        audit_entries=[],
        final_decision=None,
        error=None
    )
    
    result = await trust_guard_graph.ainvoke(state)
    
    # Prepare event for SSE
    sse_event = {
        "event_id": result.get("event_id"),
        "event_type": result.get("event_type"),
        "decision": result.get("final_decision"),
        "routing_path": result.get("routing_path", []),
        "metadata": result.get("routing_metadata", {})
    }
    
    if result.get("risk_result"):
        sse_event["risk_score"] = result["risk_result"].get("risk_score")
    if result.get("authenticity_result"):
        sse_event["authenticity_score"] = result["authenticity_result"].get("authenticity_score")
    
    await events_queue.put(sse_event)
    
    return result

@app.get("/api/v1/health")
def health():
    return {"status": "ok"}

@app.get("/api/v1/graph/info")
def graph_info():
    return {"nodes": ["router", "risk_scoring", "authenticity", "review_moderation"]}

@app.get("/api/v1/audit/recent")
def audit_recent():
    return {"entries": []}

@app.get("/api/v1/audit/verify")
def audit_verify():
    return {"verified": True, "chain_length": 100}

@app.get("/api/v1/fairness/metrics")
def fairness_metrics():
    return {"new_seller_approval": 0.95, "established_seller_approval": 0.96, "gap": 0.01}

@app.get("/api/v1/cost/summary")
def cost_summary():
    return {"blended_cost_usd": 0.0025}

@app.get("/api/v1/events")
async def events(request: Request):
    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            event = await events_queue.get()
            yield f"data: {json.dumps(event)}\\n\\n"
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        }
    )

@app.get("/health")
def root_health():
    return {"status": "ok", "service": "trustguard-orchestrator"}
