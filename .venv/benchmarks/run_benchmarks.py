import csv
import os
import sys
import time
import tracemalloc
from typing import Callable, List

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from rate_limiters import SlidingWindowCounter, SlidingWindowLog, TokenBucket

SIZES = [1000, 10000, 50000, 100000, 500000]
REPEATS = 5


def benchmark_factory(name: str, builder: Callable[[], object], n: int) -> dict:
    times: List[float] = []
    peaks_kb: List[float] = []

    for _ in range(REPEATS):
        limiter = builder()
        tracemalloc.start()
        t0 = time.perf_counter()
        for i in range(n):
            limiter.allow_request("bench_client", i * 0.001)
        elapsed = time.perf_counter() - t0
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        times.append(elapsed)
        peaks_kb.append(peak / 1024.0)

    return {
        "algorithm": name,
        "input_size": n,
        "avg_time_sec": round(sum(times) / len(times), 6),
        "avg_peak_memory_kb": round(sum(peaks_kb) / len(peaks_kb), 2),
    }


def main() -> None:
    out_dir = os.path.dirname(__file__)
    csv_path = os.path.join(out_dir, "resultados_benchmark.csv")

    rows = []
    for n in SIZES:
        rows.append(benchmark_factory("TokenBucket", lambda: TokenBucket(100, 50.0), n))
        rows.append(benchmark_factory("SlidingWindowLog", lambda: SlidingWindowLog(100, 10.0), n))
        rows.append(benchmark_factory("SlidingWindowCounter", lambda: SlidingWindowCounter(100, 10.0), n))

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["algorithm", "input_size", "avg_time_sec", "avg_peak_memory_kb"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Benchmark guardado en: {csv_path}")
    for r in rows:
        print(f"{r['algorithm']:22s} | N={r['input_size']:7d} | tiempo={r['avg_time_sec']:.6f}s | pico={r['avg_peak_memory_kb']:.2f} KB")


if __name__ == "__main__":
    main()