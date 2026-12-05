from collections import deque
from typing import Deque, Dict, Tuple


class TokenBucket:
    """Algoritmo Token Bucket con recarga perezosa (lazy refill)."""

    def __init__(self, capacity: float, refill_rate: float) -> None:
        if capacity <= 0:
            raise ValueError("La capacidad debe ser mayor que 0.")
        if refill_rate <= 0:
            raise ValueError("La tasa de recarga debe ser mayor que 0.")

        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self._buckets: Dict[str, Tuple[float, float]] = {}

    def allow_request(self, client_id: str, timestamp: float) -> bool:
        if timestamp < 0:
            raise ValueError("El timestamp no puede ser negativo.")

        ts = float(timestamp)
        if client_id not in self._buckets:
            self._buckets[client_id] = (self.capacity, ts)

        tokens, last_ts = self._buckets[client_id]
        elapsed = max(0.0, ts - last_ts)
        tokens = min(self.capacity, tokens + elapsed * self.refill_rate)

        if tokens >= 1.0:
            tokens -= 1.0
            self._buckets[client_id] = (tokens, ts)
            return True

        self._buckets[client_id] = (tokens, ts)
        return False


class SlidingWindowLog:
    """Algoritmo Sliding Window Log con registro exacto de timestamps."""

    def __init__(self, limit: int, window_size: float) -> None:
        if limit <= 0:
            raise ValueError("El límite debe ser mayor que 0.")
        if window_size <= 0:
            raise ValueError("El tamaño de ventana debe ser mayor que 0.")

        self.limit = int(limit)
        self.window_size = float(window_size)
        self._logs: Dict[str, Deque[float]] = {}

    def allow_request(self, client_id: str, timestamp: float) -> bool:
        if timestamp < 0:
            raise ValueError("El timestamp no puede ser negativo.")

        ts = float(timestamp)
        if client_id not in self._logs:
            self._logs[client_id] = deque()

        log = self._logs[client_id]
        cutoff = ts - self.window_size

        while log and log[0] <= cutoff:
            log.popleft()

        if len(log) < self.limit:
            log.append(ts)
            return True

        return False


class SlidingWindowCounter:
    """Algoritmo Sliding Window Counter con ponderación de ventana anterior."""

    def __init__(self, limit: int, window_size: float) -> None:
        if limit <= 0:
            raise ValueError("El límite debe ser mayor que 0.")
        if window_size <= 0:
            raise ValueError("El tamaño de ventana debe ser mayor que 0.")

        self.limit = int(limit)
        self.window_size = float(window_size)
        # client_id -> (window_index, curr_count, prev_count)
        self._state: Dict[str, Tuple[int, int, int]] = {}

    def allow_request(self, client_id: str, timestamp: float) -> bool:
        if timestamp < 0:
            raise ValueError("El timestamp no puede ser negativo.")

        ts = float(timestamp)
        window_idx = int(ts // self.window_size)
        elapsed_in_window = ts - (window_idx * self.window_size)

        if client_id not in self._state:
            self._state[client_id] = (window_idx, 0, 0)

        curr_idx, curr_count, prev_count = self._state[client_id]

        if window_idx > curr_idx:
            if window_idx == curr_idx + 1:
                prev_count = curr_count
            else:
                prev_count = 0
            curr_count = 0
            curr_idx = window_idx

        prev_weight = max(0.0, (self.window_size - elapsed_in_window) / self.window_size)
        estimated_count = prev_count * prev_weight + curr_count

        if estimated_count + 1.0 <= self.limit:
            curr_count += 1
            self._state[client_id] = (curr_idx, curr_count, prev_count)
            return True

        self._state[client_id] = (curr_idx, curr_count, prev_count)
        return False