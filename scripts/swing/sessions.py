"""美股交易日历(纽交所常规假日,按规则推算,不依赖外部接口)。

临时休市(如国丧日)不在内:那天会被当成交易日,波段管道会因「行情未更新」报警并停止出信号,次日自动恢复。
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")


def _nth(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    return d + timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))


def _easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    q = h + m - 7 * n + 114
    return date(y, q // 31, q % 31 + 1)


def _observed(d: date) -> date:
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


@lru_cache(maxsize=16)
def holidays(year: int) -> frozenset[date]:
    out = {
        _nth(year, 1, 0, 3),                       # 马丁路德金日
        _nth(year, 2, 0, 3),                       # 总统日
        _easter(year) - timedelta(days=2),         # 耶稣受难日
        _nth(year, 6, 0, 1) - timedelta(days=7),   # 阵亡将士纪念日(5 月最后一个周一)
        _observed(date(year, 6, 19)),
        _observed(date(year, 7, 4)),
        _nth(year, 9, 0, 1),                       # 劳动节
        _nth(year, 11, 3, 4),                      # 感恩节
        _observed(date(year, 12, 25)),
    }
    ny = date(year, 1, 1)
    if ny.weekday() != 5:                          # 元旦逢周六不补休
        out.add(_observed(ny))
    return frozenset(out)


def is_session(d: date) -> bool:
    return d.weekday() < 5 and d not in holidays(d.year)


def last_session(day: str) -> str:
    """day 当天或之前最近的交易日。"""
    d = date.fromisoformat(day)
    while not is_session(d):
        d -= timedelta(days=1)
    return d.isoformat()


def next_session(day: str) -> str:
    """day 之后的第一个交易日。"""
    d = date.fromisoformat(day) + timedelta(days=1)
    while not is_session(d):
        d += timedelta(days=1)
    return d.isoformat()


def open_utc(day: str) -> datetime:
    """当天 9:30(美东,自动处理夏令时)对应的 UTC 时间。"""
    return datetime.combine(date.fromisoformat(day), time(9, 30), NY).astimezone(timezone.utc)
