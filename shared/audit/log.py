import json
import hashlib
import uuid
import os
from datetime import datetime, timezone
from typing import Optional, List
import asyncpg
from .schema import AuditEntry, AuditChainVerificationResult

class AuditLogger:
    def __init__(self, db_url: Optional[str] = None, fallback_file: str = '/tmp/audit_log.jsonl'):
        self.db_url = db_url
        self.fallback_file = fallback_file

    async def _get_conn(self):
        if self.db_url:
            return await asyncpg.connect(self.db_url)
        return None

    def _compute_input_hash(self, features: dict) -> str:
        serialized = json.dumps(features, sort_keys=True)
        return hashlib.sha256(serialized.encode()).hexdigest()

    def _compute_entry_hash(self, prev_hash: str, agent: str, input_hash: str, decision: str, ts: datetime) -> str:
        data = f"{prev_hash}{agent}{input_hash}{decision}{ts.isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()

    async def append(self, entry_data: dict) -> AuditEntry:
        input_hash = self._compute_input_hash(entry_data.get('features', {}))
        ts = datetime.now(timezone.utc)
        
        conn = await self._get_conn()
        prev_hash = '0'
        if conn:
            try:
                row = await conn.fetchrow('SELECT entry_hash FROM audit_log ORDER BY timestamp DESC LIMIT 1')
                if row:
                    prev_hash = row['entry_hash']
            except Exception as e:
                pass
        else:
            if os.path.exists(self.fallback_file):
                try:
                    with open(self.fallback_file, 'r') as f:
                        lines = f.readlines()
                        if lines:
                            last_entry = json.loads(lines[-1])
                            prev_hash = last_entry.get('entry_hash', '0')
                except Exception:
                    pass

        agent = entry_data['agent']
        decision = entry_data['decision']
        entry_hash = self._compute_entry_hash(prev_hash, agent, input_hash, decision, ts)
        
        entry_id = str(uuid.uuid4())
        
        entry = AuditEntry(
            id=entry_id,
            agent=agent,
            input_features_hash=input_hash,
            model_version=entry_data.get('model_version', '1.0'),
            decision=decision,
            confidence=entry_data.get('confidence', 1.0),
            feature_attribution=entry_data.get('feature_attribution', {}),
            timestamp=ts,
            human_readable_reason=entry_data.get('human_readable_reason'),
            model_tier=entry_data.get('model_tier', 'standard'),
            cost_estimate_usd=entry_data.get('cost_estimate_usd', 0.0),
            prev_hash=prev_hash,
            entry_hash=entry_hash,
            seller_id=entry_data.get('seller_id'),
            buyer_id=entry_data.get('buyer_id'),
            data_region=entry_data.get('data_region', 'in-only')
        )
        
        if conn:
            try:
                await conn.execute('''
                    INSERT INTO audit_log (
                        id, agent, input_features_hash, model_version, decision, confidence,
                        feature_attribution, timestamp, human_readable_reason, model_tier,
                        cost_estimate_usd, prev_hash, entry_hash, seller_id, buyer_id, data_region
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
                ''', 
                uuid.UUID(entry.id), entry.agent, entry.input_features_hash, entry.model_version,
                entry.decision, entry.confidence, json.dumps(entry.feature_attribution), entry.timestamp,
                entry.human_readable_reason, entry.model_tier, entry.cost_estimate_usd, entry.prev_hash,
                entry.entry_hash, entry.seller_id, entry.buyer_id, entry.data_region)
            finally:
                await conn.close()
        else:
            with open(self.fallback_file, 'a') as f:
                f.write(entry.model_dump_json() + '\n')
                
        return entry

    async def verify_chain(self) -> AuditChainVerificationResult:
        conn = await self._get_conn()
        entries = []
        if conn:
            try:
                rows = await conn.fetch('SELECT * FROM audit_log ORDER BY timestamp ASC')
                entries = [dict(r) for r in rows]
            finally:
                await conn.close()
        else:
            if os.path.exists(self.fallback_file):
                with open(self.fallback_file, 'r') as f:
                    entries = [json.loads(line) for line in f if line.strip()]

        if not entries:
            return AuditChainVerificationResult(
                is_valid=True, total_entries=0, first_entry_timestamp=None,
                last_entry_timestamp=None, broken_at_entry=None, error=None
            )
            
        expected_prev = '0'
        for entry in entries:
            prev_hash = entry.get('prev_hash')
            if prev_hash != expected_prev:
                return AuditChainVerificationResult(
                    is_valid=False, total_entries=len(entries),
                    first_entry_timestamp=entries[0]['timestamp'],
                    last_entry_timestamp=entries[-1]['timestamp'],
                    broken_at_entry=str(entry['id']),
                    error="Previous hash mismatch"
                )
                
            computed_hash = self._compute_entry_hash(
                prev_hash, entry['agent'], entry['input_features_hash'], 
                entry['decision'], entry['timestamp'] if isinstance(entry['timestamp'], datetime) else datetime.fromisoformat(entry['timestamp'])
            )
            
            if computed_hash != entry['entry_hash']:
                return AuditChainVerificationResult(
                    is_valid=False, total_entries=len(entries),
                    first_entry_timestamp=entries[0]['timestamp'],
                    last_entry_timestamp=entries[-1]['timestamp'],
                    broken_at_entry=str(entry['id']),
                    error="Entry hash mismatch"
                )
                
            expected_prev = computed_hash
            
        return AuditChainVerificationResult(
            is_valid=True, total_entries=len(entries),
            first_entry_timestamp=entries[0]['timestamp'],
            last_entry_timestamp=entries[-1]['timestamp'],
            broken_at_entry=None, error=None
        )

    async def get_recent(self, limit: int = 50, agent: Optional[str] = None) -> List[AuditEntry]:
        conn = await self._get_conn()
        if conn:
            try:
                if agent:
                    rows = await conn.fetch('SELECT * FROM audit_log WHERE agent = $1 ORDER BY timestamp DESC LIMIT $2', agent, limit)
                else:
                    rows = await conn.fetch('SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT $1', limit)
                return [AuditEntry(**dict(r)) for r in rows]
            finally:
                await conn.close()
        else:
            if not os.path.exists(self.fallback_file):
                return []
            entries = []
            with open(self.fallback_file, 'r') as f:
                for line in f:
                    if line.strip():
                        entries.append(AuditEntry.model_validate_json(line))
            
            if agent:
                entries = [e for e in entries if e.agent == agent]
            return sorted(entries, key=lambda x: x.timestamp, reverse=True)[:limit]
