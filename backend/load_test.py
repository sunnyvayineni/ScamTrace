"""Measures speed. Start the app with high limits first, then run:

CHECKS_PER_MINUTE=1000000 REPORTS_PER_HOUR=1000000 uvicorn app.main:app
python load_test.py http://localhost:8000
"""
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
MESSAGES = ("Dear customer your SBI account will be blocked today, update KYC at http://sbi-kyc-{n}.example.xyz", "Your order {n} has been delivered. Thank you for shopping with us",
            "Earn Rs {n} daily from home by liking videos, message on telegram", "Meeting moved to 4 pm, please bring report {n}")


def show(name: str, times: list[float], wall: float) -> None:
    cuts = statistics.quantiles(times, n=100)
    print(f"{name}: {len(times)} requests, {len(times) / wall:.0f} per second, half under {cuts[49] * 1000:.0f} ms, 95% under {cuts[94] * 1000:.0f} ms")


def main(total: int = 2000, people: int = 10) -> None:
    with httpx.Client(base_url=BASE, timeout=30, limits=httpx.Limits(max_connections=people)) as client, ThreadPoolExecutor(people) as pool:
        def check(n: int) -> float:
            started = time.perf_counter()
            client.post("/api/v1/check", json={"text": MESSAGES[n % 4].format(n=n)}).raise_for_status()
            return time.perf_counter() - started
        started = time.perf_counter()
        times = list(pool.map(check, range(total)))
        show("Check", times, time.perf_counter() - started)

        waits = []
        for n in range(100):
            started = time.perf_counter()
            report = client.post("/api/v1/reports", json={"text": MESSAGES[0].format(n=n)}).raise_for_status().json()["id"]
            while client.get(f"/api/v1/reports/{report}").json()["status"] != "done":
                time.sleep(0.002)
            waits.append(time.perf_counter() - started)
        show("Report, from sending to processed", waits, sum(waits))


if __name__ == "__main__":
    main()
