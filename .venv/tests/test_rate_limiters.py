import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from rate_limiters import SlidingWindowCounter, SlidingWindowLog, TokenBucket


class TestRateLimiters(unittest.TestCase):
    def test_invalid_parameters(self) -> None:
        with self.assertRaises(ValueError):
            TokenBucket(0, 1.0)
        with self.assertRaises(ValueError):
            TokenBucket(5, 0)
        with self.assertRaises(ValueError):
            SlidingWindowLog(0, 10.0)
        with self.assertRaises(ValueError):
            SlidingWindowLog(5, 0)
        with self.assertRaises(ValueError):
            SlidingWindowCounter(0, 10.0)
        with self.assertRaises(ValueError):
            SlidingWindowCounter(5, 0)

    def test_negative_timestamp(self) -> None:
        tb = TokenBucket(5, 1.0)
        swl = SlidingWindowLog(5, 10.0)
        swc = SlidingWindowCounter(5, 10.0)

        for limiter in (tb, swl, swc):
            with self.assertRaises(ValueError):
                limiter.allow_request("client_1", -0.1)

    def test_token_bucket_burst_and_refill(self) -> None:
        tb = TokenBucket(capacity=3, refill_rate=1.0)
        self.assertTrue(tb.allow_request("c1", 0.0))
        self.assertTrue(tb.allow_request("c1", 0.1))
        self.assertTrue(tb.allow_request("c1", 0.2))
        self.assertFalse(tb.allow_request("c1", 0.3))

        # Tras 2 segundos se recargan ~2 tokens
        self.assertTrue(tb.allow_request("c1", 2.3))
        self.assertTrue(tb.allow_request("c1", 2.4))
        self.assertFalse(tb.allow_request("c1", 2.5))

    def test_sliding_window_log_expiration(self) -> None:
        swl = SlidingWindowLog(limit=2, window_size=10.0)
        self.assertTrue(swl.allow_request("c1", 1.0))
        self.assertTrue(swl.allow_request("c1", 5.0))
        self.assertFalse(swl.allow_request("c1", 8.0))

        # A t = 11.0, el timestamp 1.0 ya expiró (11.0 - 10.0 = 1.0)
        self.assertTrue(swl.allow_request("c1", 11.0))

    def test_sliding_window_counter_and_idle_reset(self) -> None:
        swc = SlidingWindowCounter(limit=3, window_size=10.0)
        # Ventana 0 [0, 10): 3 solicitudes permitidas
        self.assertTrue(swc.allow_request("c1", 1.0))
        self.assertTrue(swc.allow_request("c1", 2.0))
        self.assertTrue(swc.allow_request("c1", 3.0))
        self.assertFalse(swc.allow_request("c1", 4.0))

        # Salto largo de inactividad (ventana 5): sin historial previo
        self.assertTrue(swc.allow_request("c1", 52.0))

    def test_client_isolation(self) -> None:
        tb = TokenBucket(capacity=1, refill_rate=0.5)
        self.assertTrue(tb.allow_request("client_a", 0.0))
        self.assertFalse(tb.allow_request("client_a", 0.1))
        self.assertTrue(tb.allow_request("client_b", 0.1))


if __name__ == "__main__":
    unittest.main()