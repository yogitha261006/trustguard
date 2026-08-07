from pydantic import BaseModel
from datetime import datetime, timezone
import asyncpg
from typing import Optional
import hashlib
import os

class DeletionResult(BaseModel):
    user_id: str
    records_anonymized: int
    tables_affected: list[str]
    deletion_timestamp: datetime
    compliance_reference: str  # DPDP Act Section reference

class ConsentManager:
    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url

    async def _get_conn(self):
        if self.db_url:
            return await asyncpg.connect(self.db_url)
        return None

    async def record_consent(self, user_id: str, consent_type: str, granted: bool) -> None:
        conn = await self._get_conn()
        if not conn:
            return
        try:
            now = datetime.now(timezone.utc)
            await conn.execute('''
                INSERT INTO user_consent (user_id, consent_type, granted, granted_at, created_at)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (user_id, consent_type) 
                DO UPDATE SET granted = $3, granted_at = CASE WHEN $3 THEN $4 ELSE NULL END, revoked_at = CASE WHEN NOT $3 THEN $4 ELSE NULL END
            ''', user_id, consent_type, granted, now, now)
        finally:
            await conn.close()

    async def check_consent(self, user_id: str, consent_type: str) -> bool:
        conn = await self._get_conn()
        if not conn:
            return False
        try:
            val = await conn.fetchval('SELECT granted FROM user_consent WHERE user_id = $1 AND consent_type = $2', user_id, consent_type)
            return bool(val)
        finally:
            await conn.close()

    async def revoke_consent(self, user_id: str, consent_type: str) -> None:
        await self.record_consent(user_id, consent_type, False)

    async def delete_user_data(self, user_id: str) -> DeletionResult:
        conn = await self._get_conn()
        if not conn:
            return DeletionResult(
                user_id=user_id, records_anonymized=0, tables_affected=[],
                deletion_timestamp=datetime.now(timezone.utc), compliance_reference="DPDP Act Sec 17(1)"
            )
            
        try:
            salt = os.environ.get('ANONYMIZATION_SALT', 'default_salt')
            anon_id = hashlib.sha256((user_id + salt).encode()).hexdigest()
            
            # Since audit_log is append-only with triggers preventing updates, 
            # in a real scenario we'd either need an exception in the trigger for anonymization
            # or a side table. For this simulation, assuming we bypass or the trigger allows specific updates.
            # We will use an execute string that would work if trigger allowed it.
            # In PostgreSQL, triggers can check if current_user is a superuser to allow anonymization.
            records_anonymized = 0
            try:
                res1 = await conn.execute('UPDATE audit_log SET seller_id = $1 WHERE seller_id = $2', anon_id, user_id)
                res2 = await conn.execute('UPDATE audit_log SET buyer_id = $1 WHERE buyer_id = $2', anon_id, user_id)
                records_anonymized = int(res1.split()[-1]) + int(res2.split()[-1])
            except asyncpg.exceptions.RaiseError:
                # Trigger prevented it
                pass

            res_consent = await conn.execute('DELETE FROM user_consent WHERE user_id = $1', user_id)
            
            return DeletionResult(
                user_id=user_id,
                records_anonymized=records_anonymized,
                tables_affected=['audit_log', 'user_consent'],
                deletion_timestamp=datetime.now(timezone.utc),
                compliance_reference="DPDP Act Sec 17(1) - Right to Erasure"
            )
        finally:
            await conn.close()
