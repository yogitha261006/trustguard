#!/usr/bin/env python3
"""
TrustGuard — Local Dev Launcher
Starts all 4 Python services in parallel subprocesses.
No Docker needed — uses localhost networking with fallback for Redis/Postgres.
"""
import subprocess
import sys
import os
import time
import signal
import json
from pathlib import Path

ROOT = Path(__file__).parent
SERVICES = [
    {
        "name": "Risk Agent",
        "port": 8001,
        "cwd": ROOT / "services" / "risk-agent",
        "cmd": [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--reload"],
        "env_extra": {
            "POSTGRES_URL": "postgresql://trustguard:trustguard@localhost:5432/trustguard",
            "REDIS_URL": "redis://localhost:6379",
            "REGION": "in-only",
            "MODEL_VERSION": "xgb-v1.0",
        },
    },
    {
        "name": "Authenticity Agent",
        "port": 8002,
        "cwd": ROOT / "services" / "authenticity-agent",
        "cmd": [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002", "--reload"],
        "env_extra": {
            "POSTGRES_URL": "postgresql://trustguard:trustguard@localhost:5432/trustguard",
            "REGION": "in-only",
            "MODEL_VERSION": "clip-v1.0",
        },
    },
    {
        "name": "Review Agent",
        "port": 8003,
        "cwd": ROOT / "services" / "review-agent",
        "cmd": [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003", "--reload"],
        "env_extra": {
            "POSTGRES_URL": "postgresql://trustguard:trustguard@localhost:5432/trustguard",
            "REDIS_URL": "redis://localhost:6379",
            "REGION": "in-only",
            "MODEL_VERSION": "roberta-v1.0",
        },
    },
    {
        "name": "Orchestrator",
        "port": 8000,
        "cwd": ROOT / "orchestrator",
        "cmd": [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"],
        "env_extra": {
            "POSTGRES_URL": "postgresql://trustguard:trustguard@localhost:5432/trustguard",
            "REDIS_URL": "redis://localhost:6379",
            "RISK_AGENT_URL": "http://localhost:8001",
            "AUTHENTICITY_AGENT_URL": "http://localhost:8002",
            "REVIEW_AGENT_URL": "http://localhost:8003",
            "REGION": "in-only",
        },
    },
]

procs = []

def build_env(extra: dict) -> dict:
    env = os.environ.copy()
    env.update(extra)
    return env

def start_services():
    print("\n🛡️  TrustGuard — Starting services...\n")
    for svc in SERVICES:
        print(f"  ▶  {svc['name']} on :{svc['port']}")
        log_path = ROOT / f"logs/{svc['name'].lower().replace(' ', '_')}.log"
        log_path.parent.mkdir(exist_ok=True)
        log_file = open(log_path, "w")
        proc = subprocess.Popen(
            svc["cmd"],
            cwd=svc["cwd"],
            env=build_env(svc["env_extra"]),
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
        procs.append((svc["name"], proc, log_file))
        time.sleep(1.2)  # stagger starts

    print(f"""
✅  All services launched!

  API Docs:       http://localhost:8000/docs
  Risk Agent:     http://localhost:8001/health
  Auth Agent:     http://localhost:8002/health
  Review Agent:   http://localhost:8003/health
  Orchestrator:   http://localhost:8000/health

  SSE Events:     http://localhost:8000/api/v1/events

Logs are in: {ROOT}/logs/

Press Ctrl+C to stop all services.
""")

def stop_all(sig=None, frame=None):
    print("\n\nStopping all services...")
    for name, proc, log_file in procs:
        proc.terminate()
        log_file.close()
        print(f"  ✓  {name} stopped")
    sys.exit(0)

signal.signal(signal.SIGINT, stop_all)
signal.signal(signal.SIGTERM, stop_all)

if __name__ == "__main__":
    start_services()
    # Keep alive
    while True:
        time.sleep(5)
        dead = [(n, p) for n, p, _ in procs if p.poll() is not None]
        if dead:
            for name, proc in dead:
                print(f"  ⚠️  {name} exited with code {proc.returncode} — check logs/{name.lower().replace(' ', '_')}.log")
