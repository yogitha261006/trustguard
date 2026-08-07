# 🛡️ TrustGuard — Multi-Agent Trust & Safety Platform

> **AI Build 2026 · Problem 8** — Three cooperating AI agents protecting a multi-vendor e-commerce marketplace from fraud, counterfeits, and fake reviews. Built with LangGraph, XGBoost, CLIP, RoBERTa, FastAPI, and Next.js.

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://python.org)
[![Next.js 14](https://img.shields.io/badge/next.js-14-black.svg)](https://nextjs.org)
[![LangGraph](https://img.shields.io/badge/orchestration-LangGraph-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Region](https://img.shields.io/badge/data_region-🇮🇳_in--only-green.svg)](#data-residency)
[![DPDP](https://img.shields.io/badge/compliance-DPDP_Act-blue.svg)](#dpdp-compliance)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    TrustGuard Platform                          │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │               LangGraph Orchestrator (:8000)             │   │
│  │   StateGraph with deterministic routing (no free-form)   │   │
│  └──────────────────┬────────────────────────────────┬──────┘   │
│                     │                                │           │
│    ┌────────────────▼──────┐      ┌─────────────────▼──────┐   │
│    │  Risk Scoring Agent   │      │  Authenticity Agent    │   │
│    │  (:8001)              │      │  (:8002)               │   │
│    │  XGBoost + SHAP       │      │  CLIP + FAISS + Rules  │   │
│    │  <250ms p95 checkout  │      │  Listing validation    │   │
│    └────────────────┬──────┘      └─────────────────┬──────┘   │
│                     │                                │           │
│    ┌────────────────▼──────────────────────────────▼──────┐    │
│    │              Review Moderation Agent (:8003)          │    │
│    │          RoBERTa + NetworkX graph anomaly            │    │
│    └───────────────────────────────────────────────────────┘    │
│                                                                  │
│  ┌──────────────┐  ┌────────────────┐  ┌─────────────────────┐  │
│  │ Redis        │  │ PostgreSQL     │  │  Next.js Dashboard  │  │
│  │ Feature Store│  │ Audit Log      │  │  (:3000)            │  │
│  │ <5ms lookups │  │ Hash-chained   │  │  Live feed + metrics│  │
│  └──────────────┘  └────────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Three Cooperating Agents

| Agent | Trigger | Model | Latency |
|-------|---------|-------|---------|
| **Risk Scoring** | Buyer checkout | XGBoost + SHAP | <50ms (p95) |
| **Authenticity & Integrity** | Seller listing | CLIP + FAISS + rules | <500ms |
| **Review Moderation** | Review submission | RoBERTa + Graph | <200ms |

### Model Routing (Cost Efficiency)

```
Risk Score in [0.0, 0.2] ∪ [0.8, 1.0]  →  FAST  (SLM/tree only)   ~$0.000001
Risk Score in [0.35, 0.65]              →  ESCALATED (+ LLM async)  ~$0.000090
Blended cost per transaction             →  ~$0.0000063
```

---

## 🚀 Quick Start

### Prerequisites
- Docker Desktop 4.x+
- Docker Compose v2.x+

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/trustguard
cd trustguard
cp .env.example .env
# Optional: add GEMINI_API_KEY for live LLM explanations
```

### 2. Start All Services

```bash
docker compose up -d
```

This starts:
- PostgreSQL (`:5432`) with schema + seed data
- Redis (`:6379`) with feature store
- Risk Agent (`:8001`)
- Authenticity Agent (`:8002`)
- Review Moderation Agent (`:8003`)
- LangGraph Orchestrator (`:8000`)
- Next.js Dashboard (`:3000`)

### 3. Open Dashboard

Visit **http://localhost:3000** — the dashboard streams live decisions immediately.

### 4. Seed Redis Feature Store

```bash
docker exec trustguard-risk-agent-1 python feature_store/precompute.py
```

### 5. Run Demo Transactions

```bash
# Risk scoring — checkout
curl -X POST http://localhost:8000/api/v1/process \
  -H 'Content-Type: application/json' \
  -d '{
    "event_type": "checkout",
    "event_id": "demo-001",
    "event_payload": {
      "transaction_id": "txn-demo-001",
      "device_fp": "abc123",
      "ip_address": "103.21.44.100",
      "payment_method": "upi",
      "order_value_inr": 47000,
      "cod_flag": false,
      "account_id": "user-001",
      "seller_id": "seller_new_001",
      "items": [{"sku": "IPHONE15-BLK", "qty": 1, "price": 47000}]
    }
  }'

# Listing authenticity check
curl -X POST http://localhost:8000/api/v1/process \
  -H 'Content-Type: application/json' \
  -d '{
    "event_type": "listing",
    "event_id": "demo-002",
    "event_payload": {
      "listing_id": "lst-demo-001",
      "seller_id": "seller_new_001",
      "title": "Nike Air Max 270 Original 1:1 Replica",
      "description": "First copy, same as original, AAA quality",
      "brand": "Nike",
      "category": "Footwear",
      "listed_price_inr": 3500,
      "images_base64": [],
      "brand_authorized": false
    }
  }'

# Review moderation
curl -X POST http://localhost:8000/api/v1/process \
  -H 'Content-Type: application/json' \
  -d '{
    "event_type": "review",
    "event_id": "demo-003",
    "event_payload": {
      "review_id": "rev-demo-001",
      "product_id": "prod-001",
      "reviewer_id": "reviewer-001",
      "text": "Absolutely perfect product. Exactly as described. Will definitely buy again. Best purchase ever!!!",
      "rating": 5,
      "timestamp": "2026-08-07T10:00:00Z",
      "account_age_days": 2,
      "verified_purchase": false,
      "ip_address": "103.21.44.100",
      "review_velocity_24h": 12
    }
  }'
```

---

## 📊 Latency Benchmarks

Run the benchmark:

```bash
pip install httpx
python eval/latency_benchmark.py --url http://localhost:8001 --iterations 1000
```

Expected output:
```
TrustGuard Risk Scoring Agent — Latency Benchmark
==================================================
Iterations: 1000
Results (server-side inference_time_ms):
  p50:  12.4ms ✅
  p95:  47.8ms ✅
  p99: 131.2ms ✅
  max: 243.1ms ✅

SLA Target: p99 < 250ms — PASSED ✓
```

---

## 🧪 Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run all tests
pytest tests/ -v --asyncio-mode=auto

# Fairness eval (fails build if gap > 2pp)
python eval/fairness_eval.py

# Audit chain integrity check
python eval/model_eval.py --check-chain
```

---

## 🏋️ Training Models

Training scripts use synthetic data if datasets are unavailable:

```bash
# Risk model (XGBoost on IEEE-CIS synthetic data)
python training/ieee_cis_train.py --output-dir services/risk-agent/model_artifacts/

# Review classifier (RoBERTa fine-tuning)
python training/roberta_finetune.py \
  --dataset-path data/reviews/ \
  --output-dir services/review-agent/model_artifacts/ \
  --n-trials 20

# Authenticity CLIP index
python training/clip_index_build.py \
  --reference-images data/authentic_products/ \
  --output-dir services/authenticity-agent/model_artifacts/
```

---

## 🛡️ Guardrails

### 1. Audit Log Integrity
Every decision produces a hash-chained entry:
```python
entry_hash = SHA256(prev_hash || agent || input_hash || decision || timestamp)
```
Any tampering breaks the chain. Verify with:
```bash
curl http://localhost:8000/api/v1/audit/verify
```

### 2. Fairness Constraint
New seller FPR vs established seller FPR gap must be < 2 percentage points. The build fails if this is violated:
```bash
python eval/fairness_eval.py --fail-threshold 0.02
```

### 3. Data Residency (DPDP Act)
All services labeled with `trustguard.region=in-only`. In production, deploy to `ap-south-1` (AWS Mumbai). See [docs/dpdp_compliance.md](docs/dpdp_compliance.md).

---

## 🌏 Data Residency (India Region)

| Component | Local Demo | Production |
|-----------|-----------|------------|
| PostgreSQL | Docker (local) | RDS `ap-south-1`, encryption at rest |
| Redis | Docker (local) | ElastiCache `ap-south-1` |
| API compute | Docker (local) | ECS Fargate `ap-south-1` |
| Model artifacts | Local filesystem | S3 `ap-south-1` (bucket policy enforced) |
| PII fields | AES-256-GCM encrypted | AWS KMS key `ap-south-1` |

Config flag: `REGION=in-only` (enforced at data-access layer in `shared/config/settings.py`).

---

## 📁 Repository Structure

```
trustguard/
├── docker-compose.yml          # Full local deployment
├── .env.example                # Environment variables template
├── README.md
│
├── orchestrator/               # LangGraph StateGraph orchestrator (:8000)
│   ├── graph.py                # StateGraph with deterministic routing
│   ├── state.py                # Typed TrustGuardState schema
│   ├── nodes/                  # One node per agent
│   └── handoffs.py             # Structured agent handoff schemas
│
├── services/
│   ├── risk-agent/             # Risk Scoring Agent (:8001)
│   │   ├── models/             # XGBoost + SHAP
│   │   └── feature_store/      # Redis feature lookups
│   ├── authenticity-agent/     # Authenticity & Integrity Agent (:8002)
│   │   └── models/             # CLIP + FAISS + price rules
│   └── review-agent/           # Review Moderation Agent (:8003)
│       └── models/             # RoBERTa + graph anomaly
│
├── shared/                     # Shared Python libraries
│   ├── audit/                  # Hash-chained audit logger
│   ├── pii/                    # DPDP Act: tagging, encryption, consent
│   ├── fairness/               # FPR computation by seller tier
│   └── config/                 # Region enforcement settings
│
├── frontend/                   # Next.js 14 dashboard (:3000)
│   └── app/                    # App Router pages
│
├── infra/
│   ├── postgres/init.sql       # Schema + audit immutability trigger
│   └── nginx/nginx.conf        # Reverse proxy
│
├── training/                   # Offline model training scripts
├── eval/                       # Benchmarks + fairness evaluator
├── tests/                      # pytest test suite
└── docs/                       # Architecture, pitch, DPDP, demo script
```

---

## 📈 Target Metrics

| Metric | Target | How Measured |
|--------|--------|-------------|
| Checkout latency p95 | < 250ms | `eval/latency_benchmark.py` |
| Listing hold precision | > 96% | `eval/model_eval.py` |
| Review queue reduction | > 70% | Comparison with manual baseline |
| False positive rate (genuine buyers) | < 0.1% | `eval/fairness_eval.py` |
| Fairness gap (new vs established sellers) | < 2pp | `eval/fairness_eval.py` |
| Audit chain integrity | 100% | `GET /api/v1/audit/verify` |

---

## 🗺️ Roadmap

1. **v1.0** (Current) — Full MVP: all 3 agents, audit trail, fairness eval, DPDP compliance
2. **v1.1** — Real IEEE-CIS training, INNV fashion dataset for CLIP, Amazon Reviews for RoBERTa
3. **v1.2** — Real-time feature materialization with Kafka + Flink
4. **v2.0** — Production deployment to AWS ap-south-1, Prometheus/Grafana observability
5. **v2.1** — DPDP Consent Manager registration (deadline: Nov 2026)
6. **v3.0** — Cross-marketplace federation (multi-tenant architecture)

---

## 📜 DPDP Act Compliance

See [docs/dpdp_compliance.md](docs/dpdp_compliance.md) for:
- PII field tagging and encryption design
- Consent management (record, check, revoke)
- Right to erasure implementation
- Data retention policies
- Breach notification procedures

---

## 🤝 Team

Built for AI Build 2026 — Problem 8: Trust & Safety in Multi-Vendor E-Commerce.

---

*"Protecting ₹X Cr in GMV, one inference at a time."*
