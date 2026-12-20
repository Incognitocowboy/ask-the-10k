from ask10k.limits import HourlyLimit


def test_allows_up_to_the_limit_then_blocks():
    now = [0.0]
    limit = HourlyLimit(3, clock=lambda: now[0])
    assert [limit.try_use() for _ in range(4)] == [True, True, True, False]


def test_resets_after_an_hour():
    now = [0.0]
    limit = HourlyLimit(1, clock=lambda: now[0])
    assert limit.try_use()
    assert not limit.try_use()
    now[0] = 3601
    assert limit.try_use()


def test_refund_gives_a_use_back():
    limit = HourlyLimit(1, clock=lambda: 0.0)
    assert limit.try_use()
    limit.refund()
    assert limit.try_use()
