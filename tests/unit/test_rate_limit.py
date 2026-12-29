from app.core.rate_limit import RateLimiter


def test_sliding_window_and_retry_hint():
    now = [0.0]
    rl = RateLimiter(2, 60, clock=lambda: now[0])
    assert rl.check("a") is None and rl.check("a") is None
    assert rl.check("a") == 60
    assert rl.check("b") is None  # per-client
    now[0] = 61
    assert rl.check("a") is None


def test_zero_limit_disables():
    rl = RateLimiter(0, 60)
    assert all(rl.check("a") is None for _ in range(100))
