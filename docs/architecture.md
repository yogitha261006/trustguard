# TrustGuard — System Architecture

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         TrustGuard Platform                                  │
│                    Multi-Agent Trust & Safety System                         │
│                         (India Region: ap-south-1)                           │
└─────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────────┐
                              │   Next.js 14     │
                              │   Dashboard      │
                              │   (Port 3000)    │
                              │                 │
                              │ • Live Decision  │
                              │   Feed (SSE)     │
                              │ • Audit Trail    │
                              │ • Fairness Chart │
                              │ • Cost Analytics │
                              └────────┬────────┘
                                       │ SSE + REST
                                       ▼
                              ┌─────────────────┐
                              │  Nginx Proxy     │
                              │  (Port 80/443)   │
                              └────────┬────────┘
                                       │
                                       ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                    LangGraph Orchestrator (Port 8000)                     │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────────┐ │
│  │                    TrustGuardState (TypedDict)                       │ │
│  │  event_type | event_payload | risk_result | authenticity_result |   │ │
│  │  review_result | routing_path | routing_metadata | audit_entries   │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│           ┌─────────────────────────────────────────────┐               │
│           │            StateGraph (Deterministic)         │               │
│           │                                               │               │
│           │  START → [router] ─┬─→ [risk_scoring] → END  │               │
│           │                    ├─→ [authenticity] → END   │               │
│           │                    └─→ [review_mod]  → END    │               │
│           │                                               │               │
│           │  No free-form prompting. Structured handoffs. │               │
│           └─────────────────────────────────────────────┘               │
└───────────┬─────────────────────┬──────────────────────┬────────────────┘
            │ HTTP                │ HTTP                  │ HTTP
            ▼                     ▼                       ▼
┌───────────────────┐  ┌───────────────────┐  ┌───────────────────────┐
│  Risk Scoring     │  │  Authenticity &   │  │  Review Moderation    │
│  Agent (Port 8001)│  │  Integrity Agent  │  │  Agent (Port 8003)    │
│                   │  │  (Port 8002)      │  │                       │
│  ┌─────────────┐  │  │  ┌─────────────┐ │  │  ┌─────────────────┐  │
│  │ Feature     │  │  │  │ CLIP        │ │  │  │ RoBERTa         │  │
│  │ Store Lookup│  │  │  │ ViT-B/32    │ │  │  │ Classifier      │  │
│  │ (Redis, 5ms)│  │  │  │ Embedder    │ │  │  │ (fake review)   │  │
│  └─────────────┘  │  │  └─────────────┘ │  │  └─────────────────┘  │
│  ┌─────────────┐  │  │  ┌─────────────┐ │  │  ┌─────────────────┐  │
│  │ XGBoost     │  │  │  │ FAISS Index │ │  │  │ NetworkX Graph  │  │
│  │ Classifier  │  │  │  │ (512-dim)   │ │  │  │ Ring Detection  │  │
│  │ (<10ms)     │  │  │  │ ANN Search  │ │  │  │ (bipartite)     │  │
│  └─────────────┘  │  │  └─────────────┘ │  │  └─────────────────┘  │
│  ┌─────────────┐  │  │  ┌─────────────┐ │  │                       │
│  │ SHAP Tree   │  │  │  │ Price/MSRP  │ │  │  Async batch +        │
│  │ Explainer   │  │  │  │ Rules       │ │  │  near-real-time       │
│  └─────────────┘  │  │  └─────────────┘ │  │                       │
│  ┌─────────────┐  │  │  ┌─────────────┐ │  │                       │
│  │ Async LLM   │  │  │  │ Text Brand  │ │  │                       │
│  │ Explanation │  │  │  │ Classifier  │ │  │                       │
│  │ (non-block) │  │  │  └─────────────┘ │  │                       │
│  └─────────────┘  │  │                   │  │                       │
└─────────┬─────────┘  └──────────┬────────┘  └───────────┬───────────┘
          │                       │                        │
          └───────────────────────┼────────────────────────┘
                                  │ asyncpg (async writes)
                    ┌─────────────▼──────────────────────┐
                    │         PostgreSQL 16               │
                    │                                    │
                    │  Tables:                           │
                    │  ├── audit_log (append-only,       │
                    │  │   hash-chained, immutable       │
                    │  │   via UPDATE/DELETE trigger)    │
                    │  ├── user_consent (DPDP)           │
                    │  ├── user_pii (AES-256 encrypted)  │
                    │  ├── seller_profiles (tier eval)   │
                    │  ├── msrp_reference                │
                    │  ├── ring_clusters                 │
                    │  └── inference_cost_log            │
                    └────────────────────────────────────┘

                    ┌────────────────────────────────────┐
                    │         Redis 7                    │
                    │                                    │
                    │  Feature Store (TTL-based):        │
                    │  ├── feat:dev:{fp} → HSET          │
                    │  │   (ip_velocity, fraud_rate...)  │
                    │  ├── feat:ip:{md5} → HSET          │
                    │  └── feat:acct:{id} → HSET         │
                    │                                    │
                    │  SSE Queue: asyncio.Queue (in-mem) │
                    └────────────────────────────────────┘
```

---

## Agent Data Flow

### 1. Risk Scoring Agent (Checkout Path)

```
Buyer Checkout Request
        │
        ▼
POST /api/v1/process (Orchestrator)
        │
        ▼
LangGraph Router → risk_scoring node
        │
        ▼
POST /api/v1/checkout/score (Risk Agent)
        │
        ├─── 1. Redis pipeline_get_all (device + IP + account features)
        │         Key: feat:dev:{device_fp} → ip_velocity_1h, fraud_rate_7d
        │         < 5ms
        │
        ├─── 2. Feature assembly (merge Redis + request fields)
        │
        ├─── 3. XGBoost predict_proba (calibrated score 0-1)
        │         < 10ms
        │
        ├─── 4. SHAP TreeExplainer (feature attribution dict)
        │         < 10ms
        │
        ├─── 5. Decision logic:
        │         score < 0.30 → allow
        │         0.30-0.70 → hold
        │         score > 0.70 → deny
        │
        ├─── 6. Model routing:
        │         score in [0.35, 0.65] → add LLM explanation (async)
        │         otherwise → template explanation
        │
        ├─── 7. Build CheckoutDecision response (blocking path ends here)
        │         Total: ~47ms p95
        │
        └─── Background tasks (non-blocking):
                  ├── Audit log write (asyncpg INSERT)
                  └── LLM explanation generation (Gemini API)

Response to buyer checkout: decision in ~47ms ✅
```

### 2. Authenticity & Integrity Agent (Listing Path)

```
Seller Listing Submission
        │
        ▼
POST /api/v1/process (Orchestrator)
        │
        ▼
LangGraph Router → authenticity node
        │
        ▼
POST /api/v1/listing/check (Authenticity Agent)
        │
        ├─── 1. Image embedding (CLIP ViT-B/32)
        │         Base64 decode → PIL Image → CLIP processor → 512-dim vector
        │
        ├─── 2. FAISS ANN search (top-5 nearest authentic products)
        │         IndexHNSWFlat, cosine similarity (L2-normalized inner product)
        │         image_similarity_score = max cosine similarity
        │
        ├─── 3. Price deviation check (MSRP lookup from Postgres/cache)
        │         price_flag = |listed_price - msrp| / msrp > threshold
        │
        ├─── 4. Text classification (regex + keyword patterns)
        │         Counterfeit language, brand-name misuse detection
        │
        ├─── 5. Authenticity score:
        │         0.5 × image_similarity + 0.25 × price_ok + 0.25 × text_ok
        │
        ├─── 6. Decision:
        │         score ≥ 0.75 → publish
        │         score ∈ [0.45, 0.75) → hold
        │         score < 0.45 or (price_flag ∧ text_flag ∧ ¬authorized) → reject
        │
        └─── Audit log write (background)
```

### 3. Review Moderation Agent (Async Path)

```
Review Submission
        │
        ▼
POST /api/v1/process (Orchestrator)
        │
        ▼
LangGraph Router → review_moderation node
        │
        ▼
POST /api/v1/review/moderate (Review Agent)
        │
        ├─── 1. RoBERTa inference
        │         Text → tokenizer → model → fake_probability
        │         Mock: seeded by text hash, uses heuristics (length, punctuation)
        │
        ├─── 2. Graph anomaly check
        │         Add review event to NetworkX bipartite graph
        │         IP subnet cluster detection (same /24, same product, <6h)
        │         Ring confidence score from graph topology
        │
        ├─── 3. Review authenticity score:
        │         0.5 × (1 - fake_prob)
        │       + 0.2 × account_age_factor (sigmoid, max at 365d)
        │       + 0.2 × (1 - velocity_factor)
        │       + 0.1 × verified_purchase_bonus
        │
        ├─── 4. Decision:
        │         ring_confidence > 0.7 → reject
        │         authenticity_score < 0.4 → hold
        │         otherwise → approve
        │
        └─── Audit log write (background)
```

---

## Model Routing Decision Tree

```
For every inference:

risk_score or authenticity_score
            │
   ┌────────┴────────┐
score < 0.2         score > 0.8
 (allow)              (deny)
   │                    │
FAST tier            FAST tier
  SLM/tree             SLM/tree
  $0.000001            $0.000001
            │
      score in [0.2, 0.8]
            │
   ┌────────┴────────┐
[0.2, 0.35)       [0.35, 0.65]
 or (0.65, 0.8]    AMBIGUOUS ZONE
   │                    │
STANDARD tier      ESCALATED tier
  tree output         + async LLM
  $0.000001           $0.000090
```

### Cost Tracking

Every inference path logs to `inference_cost_log`:
```json
{
  "agent": "risk_scoring",
  "model_tier": "fast",
  "inference_time_ms": 12.4,
  "token_count": null,
  "cost_usd": 0.000001,
  "timestamp": "2026-08-07T21:49:37Z"
}
```

Blended cost endpoint: `GET /api/v1/cost/summary`
```json
{
  "blended_cost_per_transaction": 0.0000143,
  "by_agent": {
    "risk_scoring": {"fast_pct": 0.94, "escalated_pct": 0.06, "avg_cost": 0.0000063},
    "authenticity": {"avg_cost": 0.000005},
    "review_moderation": {"avg_cost": 0.000003}
  },
  "monthly_projection_usd": 143.0
}
```

---

## Hash-Chained Audit Log

```
Entry 1 (genesis):
  prev_hash = "0000...0000"
  data = {agent, input_hash, decision, timestamp, ...}
  entry_hash = SHA256("0000...0000" || data)

Entry 2:
  prev_hash = entry_hash(Entry 1)
  data = {...}
  entry_hash = SHA256(entry_hash(Entry 1) || data)

Entry 3:
  prev_hash = entry_hash(Entry 2)
  ...

Any modification to Entry N:
  → entry_hash(N) changes
  → entry_hash(N+1) = SHA256(new_hash(N) || data(N+1)) ≠ stored
  → Chain broken — tamper detected
```

PostgreSQL trigger prevents UPDATE/DELETE at the database level:
```sql
CREATE TRIGGER audit_log_immutable
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
```

---

## Fairness Evaluation

```python
# Run on every model evaluation / CI pipeline
evaluator = FairnessEvaluator(gap_threshold=0.02)
metrics = evaluator.compute_metrics(predictions)

# FPR = False Positive Rate
# = (predicted hold/deny | true_label = genuine) / total_genuine

# Computed separately for:
#   new_seller:     account_age < 90 days OR tx_count < 50
#   established:    account_age >= 90 days AND tx_count >= 50

# Build fails if:
if abs(metrics.new_seller_fpr - metrics.established_seller_fpr) > 0.02:
    raise FairnessViolationError(metrics)
    # Exit code 1 → CI pipeline fails
```

---

## DPDP Act Compliance Architecture

```
User PII Flow:
  Email (plaintext)
      │
      ▼
  PIIEncryption.encrypt()  →  AES-256-GCM (nonce + tag + ciphertext)
      │                        stored in user_pii.email_enc
      │
      └─→ blind_index()  →  HMAC-SHA256(email, key)
                             stored in user_pii.email_hmac (for WHERE queries)

Key Management:
  PII_ENCRYPTION_KEY → AWS KMS (ap-south-1) → PIIEncryption class
  Key rotation: 90 days

Deletion Path (DPDP Section 13):
  DELETE /api/v1/user/{id}/data
      │
      ├── Check legal holds
      ├── Delete user_pii record
      ├── Anonymize audit_log (replace PII with hash)
      ├── Revoke all consents
      ├── Purge Redis feature keys
      ├── Create PII_DELETION audit entry
      └── Publish deletion event to downstream processors
```

---

## Deployment Architecture (Production — AWS ap-south-1)

```
Route 53 (DNS)
    │
    ▼
Application Load Balancer (Mumbai)
    │
    ├─→ ECS Fargate (ap-south-1a) — Orchestrator + Risk Agent
    ├─→ ECS Fargate (ap-south-1b) — Authenticity + Review Agent
    └─→ ECS Fargate (ap-south-1c) — Next.js Dashboard
         │
         ├─→ Amazon RDS PostgreSQL 16 (Multi-AZ, ap-south-1)
         │     Encryption at rest: AWS KMS key (ap-south-1)
         │
         ├─→ Amazon ElastiCache Redis 7 (ap-south-1)
         │
         └─→ Amazon S3 (ap-south-1) — Model artifacts
               Bucket policy: aws:RequestedRegion: ap-south-1 ENFORCE
```
