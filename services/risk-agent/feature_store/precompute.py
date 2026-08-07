import asyncio
import hashlib
import random
import sys
from redis_client import FeatureStore

async def seed_redis():
    redis_url = "redis://localhost:6379/0"
    store = FeatureStore(redis_url)
    await store.connect()
    
    if not store.client:
        print("Redis not available. Exiting.")
        sys.exit(1)
        
    print("Flushing db...")
    await store.client.flushdb()
    
    pipe = store.client.pipeline()
    
    print("Generating 1000 device fingerprints...")
    for i in range(1000):
        dev_fp = f"dev_{i}"
        pipe.hset(f"feat:dev:{dev_fp}", mapping={
            'ip_velocity_1h': round(random.uniform(0, 20), 2),
            'ip_velocity_24h': round(random.uniform(5, 50), 2),
            'device_fraud_rate_7d': round(random.uniform(0, 0.05), 4),
            'last_seen_ts': 1690000000 + random.randint(0, 86400)
        })
        
    print("Generating 500 IPs...")
    for i in range(500):
        ip = f"192.168.1.{i}"
        ip_md5 = hashlib.md5(ip.encode()).hexdigest()
        pipe.hset(f"feat:ip:{ip_md5}", mapping={
            'velocity_1h': round(random.uniform(0, 10), 2),
            'velocity_24h': round(random.uniform(1, 30), 2),
            'blocked': random.choices([0, 1], weights=[0.99, 0.01])[0]
        })
        
    print("Generating 2000 accounts...")
    for i in range(2000):
        acct_id = f"user_{i}"
        pipe.hset(f"feat:acct:{acct_id}", mapping={
            'tenure_days': random.randint(0, 3650),
            'return_rate': round(random.uniform(0, 0.2), 3),
            'tx_count': random.randint(0, 500)
        })
        
    results = await pipe.execute()
    print(f"Loaded {len(results)} hashes into Redis.")

if __name__ == "__main__":
    asyncio.run(seed_redis())
