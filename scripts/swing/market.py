"""行情:Yahoo 日线 OHLCV 与波段需要的量价特征。"""
from __future__ import annotations

import statistics as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache
from typing import Any

import requests

UA = {"User-Agent": "Mozilla/5.0 (stock-intel personal research)"}


@lru_cache(maxsize=2048)
def daily(ticker: str, rng: str = "6mo") -> tuple[tuple[str, float, float, float, float, float], ...]:
    """[(date, open, high, low, close, volume)],按日期升序;缺值的交易日跳过。

    Yahoo 常在收盘后几小时(偶尔到次日)把最新一根的 close 留空,这时用 meta 里的常规时段收盘价补上。
    补不上的会被跳过,所以调用方要用 require_bar 确认最后一根就是该有的那天,不能默默用前一天的价格。
    """
    r = requests.get(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
        params={"range": rng, "interval": "1d", "includePrePost": "false"},
        headers=UA,
        timeout=30,
    )
    r.raise_for_status()
    res = (r.json().get("chart") or {}).get("result") or []
    if not res or not res[0].get("timestamp"):
        return ()
    res = res[0]
    q = res["indicators"]["quote"][0]
    meta = res.get("meta") or {}
    tz_off = meta.get("gmtoffset", -4 * 3600)
    last_price, last_time = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
    last_day = datetime.fromtimestamp(last_time + tz_off, tz=timezone.utc).date().isoformat() if last_time else None
    rows = []
    for i, ts in enumerate(res["timestamp"]):
        o, h, lo, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
        d = datetime.fromtimestamp(ts + tz_off, tz=timezone.utc).date().isoformat()
        if c is None and i == len(res["timestamp"]) - 1 and d == last_day:
            c = last_price
        if None in (o, h, lo, c):
            continue
        rows.append((d, float(o), float(h), float(lo), float(c), float(v or 0)))
    # 盘中运行时 Yahoo 会把当天未收盘的 K 线也返回,丢掉,只用完整交易日
    now_et = datetime.now(ZoneInfo("America/New_York"))
    if rows and rows[-1][0] == now_et.date().isoformat() and (now_et.hour, now_et.minute) < (16, 15):
        rows.pop()
    return tuple(rows)


class StaleData(RuntimeError):
    """最新日线不是应有的交易日。"""


def require_bar(ticker: str, rows: tuple | list, day: str) -> None:
    last = rows[-1][0] if rows else None
    if last != day:
        raise StaleData(f"{ticker} 行情只到 {last or '无'}，应为 {day}")


def features(ticker: str, spy: tuple | None = None) -> dict[str, Any] | None:
    """最近一个完整交易日的量价特征。数据不足 60 天返回 None。"""
    return features_from_rows(daily(ticker), spy if spy is not None else daily("SPY"))


def features_from_rows(rows: tuple | list, spy: tuple | list) -> dict[str, Any] | None:
    """rows 的最后一根就是「当天」;回测时传截断到信号日的 rows / spy。"""
    if len(rows) < 60:
        return None
    closes = [r[4] for r in rows]
    vols = [r[5] for r in rows]
    c = closes[-1]
    trs = [
        max(rows[i][2] - rows[i][3], abs(rows[i][2] - closes[i - 1]), abs(rows[i][3] - closes[i - 1]))
        for i in range(len(rows) - 14, len(rows))
    ]
    atr = sum(trs) / len(trs)
    avg_vol20 = st.mean(vols[-21:-1]) or 1
    sma20 = st.mean(closes[-20:])
    sma50 = st.mean(closes[-50:])
    high20_prev = max(r[2] for r in rows[-21:-1])
    f: dict[str, Any] = {
        "date": rows[-1][0],
        "close": round(c, 4),
        "ret1": c / closes[-2] - 1,
        "ret5": c / closes[-6] - 1,
        "ret20": c / closes[-21] - 1,
        "atr": round(atr, 4),
        "atr_pct": atr / c,
        "vol_ratio": vols[-1] / avg_vol20,
        "dollar_vol20": st.mean(v * p for v, p in zip(vols[-20:], closes[-20:])),
        "above_sma20": c > sma20,
        "above_sma50": c > sma50,
        "breakout20": c > high20_prev,
        "high20_prev": round(high20_prev, 4),
    }
    if len(spy) >= 21:
        sc = [r[4] for r in spy]
        f["rs20"] = f["ret20"] - (sc[-1] / sc[-21] - 1)
        f["rs5"] = f["ret5"] - (sc[-1] / sc[-6] - 1)
    return f
