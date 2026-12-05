import sys
sys.path.insert(0, "src")

from rate_limiters import SlidingWindowLog

limiter = SlidingWindowLog(limit=3, window_size=10.0)

tiempos = [1.0, 2.0, 4.0, 5.0, 12.0]

for t in tiempos:
    permitido = limiter.allow_request("user_1", t)
    print(f"Tiempo {t}s -> {'Permitida' if permitido else 'Bloqueada'}")