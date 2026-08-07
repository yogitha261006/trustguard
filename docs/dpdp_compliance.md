# TrustGuard — DPDP Act Compliance Design

## Overview

The Digital Personal Data Protection (DPDP) Act, 2023 mandates how organizations collect, process, store, and delete personal data. TrustGuard is architected to be compliant with all relevant provisions.

**Key compliance deadlines:**
- Phase 1 (Enacted): Consent requirement awareness
- Phase 2 (Nov 13, 2026): Consent Manager registration deadline
- Phase 3 (May 13, 2027): Full operational compliance

---

## PII Field Inventory

All Personally Identifiable Information fields in TrustGuard are tagged and managed:

| Field | Table | Classification | Retention | Purpose |
|-------|-------|---------------|-----------|---------|
| email | user_pii | PII:email | 365 days | Authentication |
| phone | user_pii | PII:phone | 365 days | Authentication |
| full_name | user_pii | PII:name | 365 days | Display |
| ip_address | audit_log | PII:ip | 90 days | Fraud detection |
| device_fp | audit_log | PII:device | 90 days | Fraud detection |
| buyer_id | audit_log | PII:identity | 365 days | Fraud investigation |
| seller_id | audit_log | PII:identity | 365 days | Fraud investigation |

All PII fields are:
1. **Tagged** at schema level: `COMMENT ON COLUMN ... IS 'PII:type,retention:Xd'`
2. **Encrypted at rest**: AES-256-GCM via `shared/pii/encryption.py`
3. **Searchable via blind index**: HMAC-SHA256 index for WHERE queries without decrypting
4. **Accessible only with audit trail**: Every PII access logged in `audit_log`

---

## Encryption at Rest

```python
# shared/pii/encryption.py
class PIIEncryption:
    # Key: 32 bytes from environment variable PII_ENCRYPTION_KEY
    # Never hardcoded. Rotate via AWS KMS or HashiCorp Vault.
    
    def encrypt(self, plaintext: str) -> str:
        # AES-256-GCM with random 96-bit nonce
        # Stored as base64(nonce + tag + ciphertext)
    
    def decrypt(self, ciphertext: str) -> str:
        # Decrypts stored ciphertext
```

**Key management in production:**
- `PII_ENCRYPTION_KEY` sourced from AWS KMS (ap-south-1)
- Key rotation: 90 days
- Access logging: all key usages logged in CloudTrail

---

## Consent Management

### Consent Types

| Type | Description | Lawful Basis |
|------|-------------|-------------|
| `fraud_detection` | Transaction scoring and risk assessment | Legitimate interest |
| `data_processing` | General platform data processing | Contract performance |
| `marketing` | Promotional communications | Explicit consent |
| `analytics` | Aggregated usage analytics | Legitimate interest |

### Consent Flow

```
1. User signs up → ConsentManager.record_consent(user_id, 'data_processing', granted=True)
2. User opts into marketing → record_consent(user_id, 'marketing', granted=True)
3. User opts out → record_consent(user_id, 'marketing', granted=False) → trigger_restriction()
4. Deletion request → ConsentManager.delete_user_data(user_id)
```

### API Endpoints

```
POST /api/v1/user/consent          - Record consent
GET  /api/v1/user/consent          - Check consent status
DELETE /api/v1/user/consent/{type} - Revoke consent
DELETE /api/v1/user/{id}/data      - Right to erasure
```

---

## Right to Erasure (Section 13)

When a user requests deletion:

1. **Check legal holds**: Fraud investigation, RBI mandated retention
2. **Anonymize PII**: Replace email, phone, name with `SHA256(user_id + salt)`
3. **Revoke all consents**: Mark withdrawn_at in consent_records
4. **Purge feature store**: Delete Redis keys `feat:*:{user_id}`
5. **Notify processors**: Publish deletion event to downstream systems
6. **Audit the deletion**: Create audit_log entry for PII_DELETION event
7. **Return deletion report**: records_anonymized, tables_affected, compliance_reference

```python
# DELETE /api/v1/user/{user_id}/data
async def delete_user_data(user_id: str) -> DeletionResult:
    result = await consent_manager.delete_user_data(user_id)
    return DeletionResult(
        user_id=user_id,
        records_anonymized=result.records_anonymized,
        tables_affected=result.tables_affected,
        deletion_timestamp=datetime.utcnow(),
        compliance_reference='DPDP Act 2023, Section 13 - Right to Erasure'
    )
```

---

## Data Retention

Automated retention cleanup runs daily:

```sql
-- Retained for fraud investigation (90 days)
DELETE FROM audit_log WHERE timestamp < NOW() - INTERVAL '90 days' AND agent = 'risk_scoring';

-- User PII (365 days from account creation or last activity)
DELETE FROM user_pii WHERE retention_end < NOW();
```

**Exception**: If a fraud case is under active investigation or legal hold, retention is extended until case closure.

---

## Data Residency

All data is architected to remain in India:

### Config Flag

```python
# shared/config/settings.py
class TrustGuardSettings(BaseSettings):
    region: Literal['in-only', 'global'] = 'in-only'
```

This flag is checked at the data-access layer before any write operation. In `in-only` mode:
- All PostgreSQL connections must point to `ap-south-1` RDS endpoints
- All Redis connections must point to `ap-south-1` ElastiCache endpoints
- All S3 operations enforce `aws:RequestedRegion: ap-south-1` condition
- Docker Compose labels all volumes with `trustguard.region=in-only`

### Production Mapping

| Component | AWS Service | Region |
|-----------|-------------|--------|
| PostgreSQL | Amazon RDS PostgreSQL 16 | ap-south-1 |
| Redis | Amazon ElastiCache (Redis 7) | ap-south-1 |
| API compute | Amazon ECS Fargate | ap-south-1 |
| Model artifacts | Amazon S3 | ap-south-1 |
| Encryption keys | AWS KMS | ap-south-1 |
| Logs | Amazon CloudWatch | ap-south-1 |

---

## Breach Notification (Section 8(6))

In event of a data breach involving PII:

1. **Detection**: CloudWatch anomaly detection on unusual PII access patterns
2. **Containment**: Automatic key rotation, session invalidation
3. **Assessment**: Classify breach severity (financial data = "significant harm")
4. **Notification**: Data Protection Board of India within 72 hours
5. **User notification**: Affected users within 72 hours of board notification
6. **Documentation**: Full incident report with audit trail

---

## Audit Trail for Processing

Every PII processing operation creates an audit entry:

```json
{
  "agent": "risk_scoring",
  "input_features_hash": "sha256:abc123...",
  "model_version": "xgb-v1.0",
  "decision": "hold",
  "confidence": 0.73,
  "feature_attribution": {"ip_velocity_1h": 0.42, "order_value_inr": 0.28},
  "timestamp": "2026-08-07T21:49:37+05:30",
  "human_readable_reason": "High IP velocity combined with large order value on new account",
  "prev_hash": "sha256:xyz789...",
  "entry_hash": "sha256:def456...",
  "data_region": "in-only"
}
```

This satisfies DPDP Act requirements for **demonstrating lawful processing** — every automated decision has a documented purpose, basis, and reproducible audit trail.

---

## Compliance Checklist

- [x] PII field inventory and tagging
- [x] Encryption at rest (AES-256-GCM)
- [x] Consent management (record, check, revoke)
- [x] Right to erasure implementation
- [x] Data retention policies with automated cleanup
- [x] India-only data residency (ap-south-1)
- [x] Audit trail for all processing operations
- [x] Hash-chained tamper-evident logs
- [x] Breach notification procedures documented
- [ ] Consent Manager registration (due Nov 13, 2026)
- [ ] DPO (Data Protection Officer) appointment (Phase 3)
- [ ] Privacy Notice v2.1 publication (before Phase 3)
