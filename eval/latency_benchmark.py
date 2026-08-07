import asyncio
import httpx
import time
import numpy as np

# Limit to 20 concurrent requests to prevent file descriptor exhaustion
SEMAPHORE = asyncio.Semaphore(20)

async def send_request(client, idx):
    payload = {
        "transaction_id": f"tx_{idx}",
        "device_fp": f"dev_{idx%1000}",
        "ip_address": f"192.168.1.{idx%255}",
        "payment_method": "upi",
        "order_value_inr": 1500.0 + (idx % 100),
        "cod_flag": False,
        "account_id": f"user_{idx%500}",
        "seller_id": "seller_1",
        "items": [{"sku": "item1", "price": 1500.0}]
    }
    async with SEMAPHORE:
        start = time.time()
        try:
            response = await client.post("http://127.0.0.1:8001/api/v1/checkout/score", json=payload, timeout=5.0)
            end = time.time()
            client_lat = (end - start) * 1000
            
            if response.status_code == 200:
                data = response.json()
                server_lat = data.get("inference_time_ms", 0)
                return client_lat, server_lat
            else:
                print(f"Error {response.status_code}: {response.text}")
        except Exception as e:
            print(f"Request failed: {e}")
        return None, None

async def main():
    print("Starting latency benchmark (1000 requests, max concurrency = 20)...")
    
    # Configure connection pool limits
    limits = httpx.Limits(max_keepalive_connections=20, max_connections=50)
    async with httpx.AsyncClient(limits=limits) as client:
        tasks = [send_request(client, i) for i in range(1000)]
        results = await asyncio.gather(*tasks)
        
    client_latencies = []
    server_latencies = []
    for c, s in results:
        if c is not None:
            client_latencies.append(c)
            server_latencies.append(s)
            
    if not client_latencies:
        print("No successful requests. Is the server running?")
        return
        
    p50 = np.percentile(client_latencies, 50)
    p95 = np.percentile(client_latencies, 95)
    p99 = np.percentile(client_latencies, 99)
    mean = np.mean(client_latencies)
    max_val = np.max(client_latencies)
    
    server_p50 = np.percentile(server_latencies, 50)
    server_p99 = np.percentile(server_latencies, 99)
    
    print("\n## Latency Benchmark Results")
    print("| Metric | Client-Side (ms) | Server-Side (ms) |")
    print("|--------|-------------------|------------------|")
    print(f"| p50    | {p50:.2f} | {server_p50:.2f} |")
    print(f"| p95    | {p95:.2f} | - |")
    print(f"| p99    | {p99:.2f} | {server_p99:.2f} |")
    print(f"| Mean   | {mean:.2f} | {np.mean(server_latencies):.2f} |")
    print(f"| Max    | {max_val:.2f} | {np.max(server_latencies):.2f} |")
    
    print("\nSLA check (p99 < 250ms): ", end="")
    if p99 < 250:
        print("PASSED ✅")
    else:
        print("FAILED ❌")

if __name__ == "__main__":
    asyncio.run(main())
