import redis.asyncio as redis
import structlog
import hashlib

logger = structlog.get_logger()

class FeatureStore:
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.client = None

    async def connect(self):
        try:
            self.client = redis.from_url(self.redis_url, decode_responses=True)
            await self.client.ping()
            logger.info("Connected to Redis Feature Store")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.client = None

    async def get_device_features(self, device_fp: str) -> dict:
        if not self.client: return {}
        try: return await self.client.hgetall(f"feat:dev:{device_fp}")
        except: return {}

    async def get_ip_features(self, ip_address: str) -> dict:
        if not self.client: return {}
        ip_md5 = hashlib.md5(ip_address.encode()).hexdigest()
        try: return await self.client.hgetall(f"feat:ip:{ip_md5}")
        except: return {}

    async def get_account_features(self, account_id: str) -> dict:
        if not self.client: return {}
        try: return await self.client.hgetall(f"feat:acct:{account_id}")
        except: return {}

    async def pipeline_get_all(self, device_fp: str, ip_address: str, account_id: str) -> dict:
        if not self.client:
            return self._get_fallback_features()
            
        ip_md5 = hashlib.md5(ip_address.encode()).hexdigest()
        
        try:
            pipe = self.client.pipeline()
            pipe.hgetall(f"feat:dev:{device_fp}")
            pipe.hgetall(f"feat:ip:{ip_md5}")
            pipe.hgetall(f"feat:acct:{account_id}")
            dev_feats, ip_feats, acct_feats = await pipe.execute()
            
            combined = {**dev_feats, **ip_feats, **acct_feats}
            result = {}
            for k, v in combined.items():
                try: result[k] = float(v)
                except ValueError: result[k] = v
            return result
        except Exception as e:
            logger.error(f"Redis pipeline error: {e}")
            return self._get_fallback_features()

    def _get_fallback_features(self) -> dict:
        return {
            'ip_velocity_1h': 1.0,
            'ip_velocity_24h': 5.0,
            'device_fraud_rate_7d': 0.01,
            'velocity_1h': 1.0,
            'velocity_24h': 3.0,
            'blocked': 0,
            'tenure_days': 100,
            'return_rate': 0.0,
            'tx_count': 5
        }

    async def update_features(self, device_fp: str, ip_address: str, account_id: str, event: dict):
        pass # To be implemented
