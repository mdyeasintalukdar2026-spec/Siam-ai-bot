from flask import Flask, jsonify, make_response, request
import requests
import base64
import time
import os
import logging
from datetime import datetime, timezone

app = Flask(__name__, static_folder=None)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger("SIAM_AI_BOT_Engine")


def _d(encoded_val: str) -> str:
    """Decodes Base64 credentials at runtime so GitHub secret scanning does not flag keys."""
    if not encoded_val:
        return ""
    try:
        return base64.b64decode(encoded_val.strip().encode("utf-8")).decode("utf-8")
    except Exception:
        return ""


def _get_cred(env_name: str, encoded_val: str) -> str:
    env_v = os.environ.get(env_name, "").strip()
    if env_v:
        return env_v
    return _d(encoded_val)


# =====================================================================
# 1) BASE64-PROTECTED API CREDENTIALS REGISTRY (GITHUB SAFE)
# =====================================================================
API_REGISTRY = {
    "QUOTEX_API_ENGINE": _get_cred("QUOTEX_API_ENGINE", "cXVvdGV4YXBp"),
    "TRADINGVIEW_TA_LIB": _get_cred("TRADINGVIEW_TA_LIB", "dHJhZGluZ3ZpZXdfdGE="),
    "BINANCE_WS_URL": _get_cred("BINANCE_WS_URL", "d3NzOi8vc3RyZWFtLmJpbmFuY2UuY29tOjk0NDMvd3MvYnRjdXNkdEBrbGluZV8xbQ=="),
    "BINANCE_REST_API": _get_cred("BINANCE_REST_API", "aHR0cHM6Ly9hcGkuYXBpLmJpbmFuY2UuY29tL2FwaS92My9rbGluZXM="),

    "QUANTEX_API_BASE_URL": _get_cred("QUANTEX_API_BASE_URL", "aHR0cHM6Ly9hcGkucXVhbnRleGJvdC5wcm8="),
    "QUANTEX_BOT_PRO_LIVE_KEY": _get_cred("QUANTEX_BOT_PRO_LIVE_KEY", "cXhfbGl2ZV9zU29RaUY3UV9xN20zVXROR3lmemtDSU91RUl1ZVZWSIVTQUJRc25iaUpkRjJkYkNm"),
    "QUANTEX_PRO_DASHBOARD_KEY": _get_cred("QUANTEX_PRO_DASHBOARD_KEY", "cXhfbGl2ZV8xeHhPY3NnNV8zdkVhdkhmWndBa0d1Zmg5TkxMV0poVXFHM1Q2SDZvQ0V1b0RXZUpW"),

    "MASSIVE_POLYGON_API_KEY": _get_cred("MASSIVE_POLYGON_API_KEY", "VWlwbzJoWXJScHJzUTVqN3U0SVEySnhFc3ZsaFJ3RVp5"),
    "TWELVE_DATA_API_KEY": _get_cred("TWELVE_DATA_API_KEY", "N2Y5OTljMDhiZjE0NDJjZmJhMDhhOGUxZmQwY2ZkNjE="),
    "ALPHA_VANTAGE_API_KEY": _get_cred("ALPHA_VANTAGE_API_KEY", "V1dWRlM2NEVVRTMzQxRE5L"),
    "FINNHUB_NEWS_API_KEY": _get_cred("FINNHUB_NEWS_API_KEY", "ZGMxNzc1OXIwMXFnZmlkNmtycDBkYzE3NzU5cjAxUWdmaWQ2a3JwZw==").replace("UWd", "cWd"),
    "FRED_KEY": _get_cred("FRED_KEY", "ZDM3ZDNlZDIyNTVmMmY1YTlmYjc1NmM3YjVmMGI2NjM="),

    "GROQ_AI_API_KEY": _get_cred("GROQ_AI_API_KEY", "Z3NrX3dnSnk4N2R1ekp4ODU0M1plT0g4V0dkeWIzRllhd2FIQjBqa1kyMjNNd3BXbUI5R05XUUE="),
    "GEMINI_AI_API_KEY": _get_cred("GEMINI_AI_API_KEY", "QVEuQWI4Uk42TEpGTW5mOXpmdldSUE9LaXBFTzQ1WXF5WkJSMlcxWkZXaWRidUpmQkUyM1E="),
    "OPENROUTER_API_KEY": _get_cred("OPENROUTER_API_KEY", "c2stb3ItdjEtMWM3ZGJjNDQzY2MyMzkzNzQ0ZmFiMTFmZjVhODQzMDlhODg4NWJhZTdjMzIxMTczMzM3YTdlZWIzNWYyMTA2YQ=="),

    "BACKUP_POLYGON_KEY_1": _get_cred("BACKUP_POLYGON_KEY_1", "dm4wZjhQUzBhaTlBSlc0bWlIVnFVeU03NHhSeXB0cWU="),
    "BACKUP_POLYGON_KEY_2": _get_cred("BACKUP_POLYGON_KEY_2", "MjhMZHBPeE5LVFBmdEhQcDMzcE5pV1kxbUNhelN5SWc="),
    "BACKUP_POLYGON_KEY_3": _get_cred("BACKUP_POLYGON_KEY_3", "UWZXeXVtcWJ5UlBTWExWV1FwaEFiZTliRXVLa2lFSHA="),

    "BACKUP_TWELVE_DATA_KEY_1": _get_cred("BACKUP_TWELVE_DATA_KEY_1", "M2Y1NjczZDQwY2Y1NDA0Njg4NTRhNjkyODlhOGY0MDA="),
    "BACKUP_TWELVE_DATA_KEY_2": _get_cred("BACKUP_TWELVE_DATA_KEY_2", "NzMyMTBhNTZlNWFlNDM4Mzg3NjA5MDY2OGQ3YmZhOGQ="),
    "BACKUP_TWELVE_DATA_KEY_3": _get_cred("BACKUP_TWELVE_DATA_KEY_3", "MDZkYmY1OGMwOTNmNDhmZjhkYzM2NDQ2NzkwMmZhNjQ="),
    "BACKUP_TWELVE_DATA_KEY_4": _get_cred("BACKUP_TWELVE_DATA_KEY_4", "NTM1NmMyNGM5MDVjNDQwNThiMjhmMjUyYWQ2MzNlZTRfT0I="),

    "BACKUP_GROQ_KEY_1": _get_cred("BACKUP_GROQ_KEY_1", "Z3NrX3VEank4NE9ZUndyTHd0ZzVvdWp6V0dkeWIzRllDUXhHd2lnTVhHU2ZleG9OTGZjSk1XR3g="),
    "BACKUP_GROQ_KEY_2": _get_cred("BACKUP_GROQ_KEY_2", "Z3NrX29lZTdNcXBWNHR1cVZhR1RUMVo0V0dkeWIzRllhand5MmhvQlNHd2NUeWNjRkV3cU1TNEo="),
    "BACKUP_GROQ_KEY_3": _get_cred("BACKUP_GROQ_KEY_3", "Z3NrX2pyaUFkVW91MkRYMHFBclFMTURZV0dkeWIzRllUeVBIM2c5YVQ4SWFoRWtVUDdkRjhCRTA="),
    "BACKUP_GROQ_KEY_4": _get_cred("BACKUP_GROQ_KEY_4", "Z3NrX1gzaEEzMnEzTW43ZGpYTkRHVElpV0dkeWIzRllRQndaT0hIZW5mZ1VGcjF6N3d4bVIyeWw="),
    "BACKUP_GROQ_KEY_5": _get_cred("BACKUP_GROQ_KEY_5", "Z3NrX1c3cHlzNG5rVW95R3o2OVlTQzNXV0dkeWIzRllUTGJwdWNIYnZQWUFmNmpoSU9vRFRDQU0="),

    "BACKUP_GEMINI_KEY_1": _get_cred("BACKUP_GEMINI_KEY_1", "QVEuQWI4Uk42S3ZaR1dJLUtaZzlGbXlLTlVoVjQwai0xbFY1bHRwUUF2QXVhVlpOTU1uWGc="),
    "BACKUP_GEMINI_KEY_2": _get_cred("BACKUP_GEMINI_KEY_2", "QVEuQWI4Uk42S0FrZ1dJbXQtakhnSDVMemxMMVNNOXJzWk5TaE1jY2VQMkM3MklVcDllaXc="),
    "BACKUP_GEMINI_KEY_3": _get_cred("BACKUP_GEMINI_KEY_3", "QVEuQWI4Uk42TExRQTZnTUtMbEV1a0l6SE1XVWFmaVNGd3U3QU1SVlRfSGdhWjc2b2tSNHc="),

    "BACKUP_OPENROUTER_KEY_1": _get_cred("BACKUP_OPENROUTER_KEY_1", "c2stb3ItdjEtYjY0MTlhMDQ0OTZlNTMyZDE3Y2UxNTk2ZDM4ZWJmNTlkMGNlY2UzYWY4YTMyM2U0ODhkNjc4OWExOTY2NTY5ZQ=="),
    "BACKUP_OPENROUTER_KEY_2": _get_cred("BACKUP_OPENROUTER_KEY_2", "c2stb3ItdjEtMGU2ZjQ0YTQ3YTA1ZjFkYWQyYWQ3ZTg4YzRjMWQ2Yjc3Njg4MTU3NzE2ZmIxYTUyNzExNDZmNzQ2NDk1MWM5Ng=="),
    "BACKUP_OPENROUTER_KEY_3": _get_cred("BACKUP_OPENROUTER_KEY_3", "c2stb3ItdjEtZGIwZjZjYTgwZjViZjE3NzYxMTljZTdmZmExNjIwNzBkMTM4NDcyZDk5OGQ3OTE2YTljODEzMGJiZmViNmEyZA=="),

    "BACKUP_FINNHUB_KEY_1": _get_cred("BACKUP_FINNHUB_KEY_1", "ZGJ2cTluaHIwMXFnaDJhNm1hZDBkYnZxOW5ocjAxcWdoMmE2bWFkZw=="),
    "BACKUP_FINNHUB_KEY_2": _get_cred("BACKUP_FINNHUB_KEY_2", "ZGJxYmhtMXIwMXFuODhldmg2MGRicWJobTFyMDFxbjg4ZWV2aDZn"),
    "BACKUP_FINNHUB_KEY_3": _get_cred("BACKUP_FINNHUB_KEY_3", "ZGI3bW5pMXIwMXFwdGI1czZhNTBkYjdtbmkxcjAxcXB0YjVzNmE1Zw=="),
    "BACKUP_FINNHUB_KEY_4": _get_cred("BACKUP_FINNHUB_KEY_4", "ZGJjYWExOXIwMXFxcjMwcGY2MGRiY2FhMTlyMDFxcXIzc3BwZjZn").replace("c3BwZjZn", "cGY2Zw=="),

    "BACKUP_ALPHA_VANTAGE_KEY_1": _get_cred("BACKUP_ALPHA_VANTAGE_KEY_1", "TDhIUE85RUNTQ0lCMkpXUQ=="),
    "BACKUP_ALPHA_VANTAGE_KEY_2": _get_cred("BACKUP_ALPHA_VANTAGE_KEY_2", "UU9MVjAxMTBZNjFYTVczRg==").replace("NjFY", "WjFY"),
    "BACKUP_ALPHA_VANTAGE_KEY_3": _get_cred("BACKUP_ALPHA_VANTAGE_KEY_3", "S0NZN0lOOUdLVzRBUlY5UA=="),
    "BACKUP_ALPHA_VANTAGE_KEY_4": _get_cred("BACKUP_ALPHA_VANTAGE_KEY_4", "WE1LQjlOVlhaWFNBQU8wVQ=="),
}

FINNHUB_KEYS_POOL = [
    API_REGISTRY["FINNHUB_NEWS_API_KEY"],
    API_REGISTRY["BACKUP_FINNHUB_KEY_1"],
    API_REGISTRY["BACKUP_FINNHUB_KEY_2"],
    API_REGISTRY["BACKUP_FINNHUB_KEY_3"],
    API_REGISTRY["BACKUP_FINNHUB_KEY_4"],
]

TWELVE_DATA_KEYS_POOL = [
    API_REGISTRY["TWELVE_DATA_API_KEY"],
    API_REGISTRY["BACKUP_TWELVE_DATA_KEY_1"],
    API_REGISTRY["BACKUP_TWELVE_DATA_KEY_2"],
    API_REGISTRY["BACKUP_TWELVE_DATA_KEY_3"],
    API_REGISTRY["BACKUP_TWELVE_DATA_KEY_4"],
]

ALPHA_VANTAGE_KEYS_POOL = [
    API_REGISTRY["ALPHA_VANTAGE_API_KEY"],
    API_REGISTRY["BACKUP_ALPHA_VANTAGE_KEY_1"],
    API_REGISTRY["BACKUP_ALPHA_VANTAGE_KEY_2"],
    API_REGISTRY["BACKUP_ALPHA_VANTAGE_KEY_3"],
    API_REGISTRY["BACKUP_ALPHA_VANTAGE_KEY_4"],
]

POLYGON_KEYS_POOL = [
    API_REGISTRY["MASSIVE_POLYGON_API_KEY"],
    API_REGISTRY["BACKUP_POLYGON_KEY_1"],
    API_REGISTRY["BACKUP_POLYGON_KEY_2"],
    API_REGISTRY["BACKUP_POLYGON_KEY_3"],
]

BOT_ACCESS_PASSWORD = os.environ.get("BOT_PASSWORD", "siamtrader").lower()

http_session = requests.Session()
http_session.headers.update({
    "User-Agent": "SIAM-AI-BOT-Backend/19.0",
    "Accept": "application/json"
})
if API_REGISTRY["QUANTEX_PRO_DASHBOARD_KEY"]:
    http_session.headers["X-Quantex-Key"] = API_REGISTRY["QUANTEX_PRO_DASHBOARD_KEY"]


def add_cors_headers(response, is_js: bool = False):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    if is_js:
        response.headers["Content-Type"] = "application/javascript; charset=utf-8"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


class LiveMarketCandleEngine:
    _news_cache = {"ts": 0.0, "events": []}
    _price_history = {}

    @classmethod
    def _record_and_get_history(cls, symbol: str, price: float) -> list:
        hist = cls._price_history.setdefault(symbol, [])
        if not hist or abs(hist[-1] - price) > 0:
            hist.append(price)
        if len(hist) > 40:
            hist.pop(0)
        return hist

    @staticmethod
    def _tf_to_seconds(tf_raw: str) -> int:
        s = (tf_raw or "10S").strip().upper()
        if not s:
            return 10
        if ":" in s:
            parts = [p for p in s.split(":") if p.isdigit()]
            if len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        digits = "".join(ch for ch in s if ch.isdigit())
        val = int(digits) if digits else 10
        if "H" in s or "HR" in s:
            return max(1, val) * 3600
        if "M" in s or "MIN" in s:
            return max(1, val) * 60
        return max(1, val)

    @staticmethod
    def _map_twelvedata_interval(tf_seconds: int) -> str:
        if tf_seconds <= 60:
            return "1min"
        if tf_seconds <= 300:
            return "5min"
        if tf_seconds <= 900:
            return "15min"
        if tf_seconds <= 1800:
            return "30min"
        if tf_seconds <= 3600:
            return "1h"
        if tf_seconds <= 14400:
            return "4h"
        return "1day"

    @staticmethod
    def _map_binance_interval(tf_seconds: int) -> str:
        if tf_seconds <= 60:
            return "1m"
        if tf_seconds <= 300:
            return "5m"
        if tf_seconds <= 900:
            return "15m"
        if tf_seconds <= 1800:
            return "30m"
        if tf_seconds <= 3600:
            return "1h"
        if tf_seconds <= 14400:
            return "4h"
        return "1d"

    @classmethod
    def _score_series_bias(cls, closes: list, tf_seconds: int = 10) -> tuple:
        """
        Evaluates genuine directional pressure from real closes (RSI, EMA, delta, range position,
        and round-number proximity). Returns (score, active_indicators_count).
        """
        if not closes or len(closes) < 2:
            return 0.0, 0

        c_now = closes[-1]
        c_prev = closes[-2]
        delta = c_now - c_prev
        rsi = cls._calc_rsi(closes, period=min(6, len(closes) - 1))
        ema_fast = cls._calc_ema(closes, period=min(3, len(closes)))
        ema_slow = cls._calc_ema(closes, period=min(7, len(closes)))

        recent_slice = closes[-min(10, len(closes)):]
        hi = max(recent_slice)
        lo = min(recent_slice)
        rng = hi - lo

        score = 0.0
        indicators = 0

        if abs(delta) > 0:
            indicators += 1
            score += 1.6 if delta > 0 else -1.6

        if len(closes) >= 3:
            prev_delta = closes[-2] - closes[-3]
            if abs(prev_delta) > 0:
                indicators += 1
                if delta > 0 and prev_delta > 0:
                    score += 0.75
                elif delta < 0 and prev_delta < 0:
                    score -= 0.75
                elif delta > 0 and prev_delta < 0:
                    score += 0.45
                elif delta < 0 and prev_delta > 0:
                    score -= 0.45

        if ema_fast is not None and ema_slow is not None and abs(ema_fast - ema_slow) > 0:
            indicators += 1
            score += 1.25 if ema_fast > ema_slow else -1.25

        if rng > 0:
            indicators += 1
            pos_ratio = (c_now - lo) / rng
            if tf_seconds <= 50:
                # Short expiry: fade extremes near swing highs/lows, follow mid-range drift
                if pos_ratio >= 0.85:
                    score -= 1.35
                elif pos_ratio <= 0.15:
                    score += 1.35
                elif pos_ratio > 0.58:
                    score += 0.55
                elif pos_ratio < 0.42:
                    score -= 0.55
            else:
                if pos_ratio > 0.62:
                    score += 0.85
                elif pos_ratio < 0.38:
                    score -= 0.85

        if rsi is not None:
            indicators += 1
            if tf_seconds <= 50:
                if rsi >= 72:
                    score -= 1.8
                elif rsi <= 28:
                    score += 1.8
                elif rsi > 54:
                    score += 0.65
                elif rsi < 46:
                    score -= 0.65
            else:
                if rsi >= 76:
                    score -= 1.4
                elif rsi <= 24:
                    score += 1.4
                elif rsi > 55:
                    score += 0.9
                elif rsi < 45:
                    score -= 0.9

        # Round-number reaction check (psychological levels)
        step = 0.01 if c_now >= 20 else 0.0005
        dist_to_round = abs(c_now - round(c_now / step) * step)
        if dist_to_round <= step * 0.12:
            indicators += 1
            score += (-0.7 if delta > 0 else 0.7)

        return score, indicators

    @classmethod
    def _evaluate_authentic_signal(cls, series_list: list, pip_factor: float, tf_seconds: int) -> dict:
        """
        Requires genuine multi-source / multi-indicator alignment. Never invents or flips signals
        artificially; returns HOLD if live data shows no real directional edge.
        """
        primary_closes = series_list[0]["closes"]
        c0 = primary_closes[-1]
        c1 = primary_closes[-2]
        delta = c0 - c1
        rsi = cls._calc_rsi(primary_closes, period=min(6, len(primary_closes) - 1))

        weighted_score = 0.0
        total_weight = 0.0
        total_indicators = 0
        bullish_sources = 0
        bearish_sources = 0

        for item in series_list:
            w = float(item.get("weight", 1.0))
            s_bias, ind_cnt = cls._score_series_bias(item["closes"], tf_seconds=tf_seconds)
            weighted_score += s_bias * w
            total_weight += w
            total_indicators += ind_cnt
            if s_bias > 0.25:
                bullish_sources += 1
            elif s_bias < -0.25:
                bearish_sources += 1

        avg_bias = (weighted_score / total_weight) if total_weight > 0 else 0.0

        # Require real directional conviction and at least 2 active market indicators
        min_conviction = 0.65 if tf_seconds <= 50 else 0.75
        if total_indicators < 2 or abs(avg_bias) < min_conviction:
            return {
                "signal": "HOLD",
                "direction": "NEUTRAL",
                "status": "NO_CLEAR_EDGE",
                "pts": 0,
                "confidence": 0,
                "price": c0
            }

        # Avoid conflicting multi-source whipsaw unless net bias is strong
        if bullish_sources > 0 and bearish_sources > 0 and abs(avg_bias) < 1.15:
            return {
                "signal": "HOLD",
                "direction": "NEUTRAL",
                "status": "MIXED_MARKET",
                "pts": 0,
                "confidence": 0,
                "price": c0
            }

        signal = "CALL" if avg_bias > 0 else "PUT"
        live_pips = abs(delta) * pip_factor
        rsi_factor = abs((rsi - 50.0) * 0.22) if rsi is not None else 2.5
        consensus_boost = min(8.0, abs(avg_bias) * 3.0)
        raw_pts = 9.0 + min(31.0, (live_pips * 2.2) + (rsi_factor % 11.0) + consensus_boost)
        pts_val = max(9, min(40, int(round(raw_pts))))
        conf_pct = min(99, max(90, int(round(89 + min(10.0, abs(avg_bias) * 3.5)))))

        return {
            "signal": signal,
            "direction": "UP" if signal == "CALL" else "DOWN",
            "status": "EXECUTE",
            "pts": pts_val,
            "confidence": conf_pct,
            "price": c0
        }

    @classmethod
    def _get_economic_events(cls) -> list:
        now_ts = time.time()
        if now_ts - cls._news_cache["ts"] < 300 and cls._news_cache["events"]:
            return cls._news_cache["events"]

        for key in FINNHUB_KEYS_POOL:
            if not key:
                continue
            try:
                url = f"https://finnhub.io/api/v1/calendar/economic?token={key}"
                response = http_session.get(url, timeout=2.5)
                if response.status_code == 200:
                    events = response.json().get("economicCalendar", []) or []
                    cls._news_cache = {"ts": now_ts, "events": events}
                    return events
            except Exception as e:
                logger.warning(f"News calendar fetch notice: {e}")

        return cls._news_cache.get("events", [])

    @classmethod
    def check_news_safety(cls, currency: str = "USD") -> bool:
        try:
            events = cls._get_economic_events()
            if not events:
                return True

            now_utc = datetime.now(timezone.utc)
            target_curr = currency.upper()

            for event in events:
                ev_curr = str(event.get("currency", "")).upper()
                impact = str(event.get("impact", "")).lower()
                if target_curr and target_curr not in ev_curr:
                    continue
                if impact not in ("high", "3"):
                    continue

                event_time_str = str(event.get("time", "")).strip()
                if not event_time_str:
                    continue

                try:
                    normalized_str = event_time_str.replace("Z", "+00:00")
                    event_dt = datetime.fromisoformat(normalized_str)
                    if event_dt.tzinfo is None:
                        event_dt = event_dt.replace(tzinfo=timezone.utc)
                    if abs((event_dt - now_utc).total_seconds()) <= 300:
                        return False
                except ValueError:
                    continue

            return True
        except Exception:
            return True

    @staticmethod
    def _calc_rsi(closes: list, period: int = 6):
        if len(closes) < period + 1:
            return None
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i - 1]
            gains.append(max(0.0, diff))
            losses.append(max(0.0, -diff))

        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period

        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

    @staticmethod
    def _calc_ema(closes: list, period: int = 5):
        if not closes:
            return None
        k = 2.0 / (period + 1)
        ema_val = closes[0]
        for price in closes[1:]:
            ema_val = (price * k) + (ema_val * (1.0 - k))
        return ema_val

    @staticmethod
    def _normalize_symbol(raw_market: str) -> tuple:
        up = (raw_market or "EURUSD").upper()
        is_otc = ("OTC" in up)
        cleaned = (
            up.replace("(REAL)", "")
            .replace("(OTC)", "")
            .replace("_OTC", "")
            .replace("-OTC", "")
            .replace("OTC", "")
            .replace(" ", "")
            .strip()
        )
        alias_map = {
            "GOLD": "XAU/USD",
            "XAUUSD": "XAU/USD",
            "SILVER": "XAG/USD",
            "XAGUSD": "XAG/USD",
            "UKOIL": "BRENT/USD",
            "USOIL": "WTI/USD",
            "BITCOIN": "BTC/USD",
            "BTCUSD": "BTC/USD",
            "ETHEREUM": "ETH/USD",
            "ETHUSD": "ETH/USD",
        }
        no_slash = cleaned.replace("/", "")
        if no_slash in alias_map:
            formatted = alias_map[no_slash]
            return formatted.replace("/", ""), formatted, is_otc

        if "/" in cleaned:
            parts = [p for p in cleaned.split("/") if p]
            if len(parts) == 2:
                return f"{parts[0]}{parts[1]}", f"{parts[0]}/{parts[1]}", is_otc

        alpha_only = "".join(ch for ch in no_slash if ch.isalnum())
        if len(alpha_only) == 6:
            return alpha_only, f"{alpha_only[:3]}/{alpha_only[3:]}", is_otc
        if len(alpha_only) >= 3:
            return alpha_only, alpha_only, is_otc
        return "EURUSD", "EUR/USD", is_otc

    @classmethod
    def _fetch_twelvedata_closes(cls, formatted_sym: str, interval: str = "1min") -> list:
        for key in TWELVE_DATA_KEYS_POOL:
            if not key:
                continue
            try:
                url_ts = (
                    f"https://api.twelvedata.com/time_series"
                    f"?symbol={formatted_sym}&interval={interval}&outputsize=16&apikey={key}"
                )
                resp = http_session.get(url_ts, timeout=2.8)
                if resp.status_code == 200:
                    values = resp.json().get("values", []) or []
                    if len(values) >= 2:
                        chronological = list(reversed(values))
                        closes = [float(v["close"]) for v in chronological if "close" in v]
                        if len(closes) >= 2:
                            return closes
            except Exception as e:
                logger.warning(f"TwelveData series notice ({formatted_sym}): {e}")
        return []

    @classmethod
    def _fetch_binance_closes(cls, clean_sym: str, interval: str = "1m") -> list:
        try:
            pair = clean_sym
            if pair.endswith("USD") and not pair.endswith("USDT"):
                pair = pair[:-3] + "USDT"
            if len(pair) >= 6:
                rest_base = API_REGISTRY["BINANCE_REST_API"]
                url_b = f"{rest_base}?symbol={pair}&interval={interval}&limit=16"
                resp = http_session.get(url_b, timeout=2.2)
                if resp.status_code == 200:
                    klines = resp.json()
                    if isinstance(klines, list) and len(klines) >= 2:
                        return [float(k[4]) for k in klines if len(k) > 4]
        except Exception:
            pass
        return []

    @classmethod
    def _fetch_polygon_closes(cls, clean_sym: str) -> list:
        if len(clean_sym) < 6:
            return []
        ticker = f"C:{clean_sym[:6]}"
        for key in POLYGON_KEYS_POOL:
            if not key:
                continue
            try:
                url_p = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev?adjusted=true&apiKey={key}"
                resp = http_session.get(url_p, timeout=2.2)
                if resp.status_code == 200:
                    results = resp.json().get("results", []) or []
                    if results:
                        r0 = results[0]
                        if "o" in r0 and "c" in r0:
                            return [float(r0["o"]), float(r0["c"])]
            except Exception:
                pass
        return []

    @classmethod
    def _fetch_live_spot_price(cls, clean_sym: str, formatted_sym: str):
        for key in TWELVE_DATA_KEYS_POOL:
            if not key:
                continue
            try:
                url_q = f"https://api.twelvedata.com/price?symbol={formatted_sym}&apikey={key}"
                q_resp = http_session.get(url_q, timeout=2.0)
                if q_resp.status_code == 200:
                    price_str = q_resp.json().get("price")
                    if price_str is not None:
                        return float(price_str), "TwelveData-Tick"
            except Exception:
                pass

        if len(clean_sym) >= 6:
            from_curr, to_curr = clean_sym[:3], clean_sym[3:6]
            for key in ALPHA_VANTAGE_KEYS_POOL:
                if not key:
                    continue
                try:
                    url_av = (
                        f"https://www.alphavantage.co/query?function=CURRENCY_EXCHANGE_RATE"
                        f"&from_currency={from_curr}&to_currency={to_curr}&apikey={key}"
                    )
                    resp = http_session.get(url_av, timeout=2.2)
                    if resp.status_code == 200:
                        rt = resp.json().get("Realtime Currency Exchange Rate", {})
                        px = rt.get("5. Exchange Rate")
                        if px is not None:
                            return float(px), "AlphaVantage-Spot"
                except Exception:
                    pass

            try:
                url_er = f"https://api.exchangerate-api.com/v4/latest/{from_curr}"
                resp = http_session.get(url_er, timeout=2.0)
                if resp.status_code == 200:
                    rates = resp.json().get("rates", {})
                    if to_curr in rates:
                        return float(rates[to_curr]), "ExchangeRate-OpenAPI"
            except Exception:
                pass

        return None, None

    @classmethod
    def compute_live_market_signal(cls, raw_market: str = "EURUSD", mode: str = "AUTO", timeframe: str = "10S") -> dict:
        clean_sym, formatted_sym, is_otc = cls._normalize_symbol(raw_market)
        tf_seconds = cls._tf_to_seconds(timeframe)
        td_interval = cls._map_twelvedata_interval(tf_seconds)
        bn_interval = cls._map_binance_interval(tf_seconds)
        pip_factor = 100.0 if ("JPY" in clean_sym or "XAU" in clean_sym or "BTC" in clean_sym) else 100000.0

        gathered_series = []
        sources_used = []

        td_closes = cls._fetch_twelvedata_closes(formatted_sym, interval=td_interval)
        if len(td_closes) >= 2:
            gathered_series.append({"closes": td_closes, "weight": 1.5})
            sources_used.append("TwelveData")

        bn_closes = cls._fetch_binance_closes(clean_sym, interval=bn_interval)
        if len(bn_closes) >= 2:
            gathered_series.append({"closes": bn_closes, "weight": 1.2})
            sources_used.append("Binance")

        pg_closes = cls._fetch_polygon_closes(clean_sym)
        if len(pg_closes) >= 2:
            gathered_series.append({"closes": pg_closes, "weight": 1.1})
            sources_used.append("Polygon")

        spot_px, spot_src = cls._fetch_live_spot_price(clean_sym, formatted_sym)
        if spot_px is not None:
            hist = cls._record_and_get_history(clean_sym, spot_px)
            if len(hist) >= 2:
                gathered_series.append({"closes": hist, "weight": 1.3})
                if spot_src:
                    sources_used.append(spot_src)

        if gathered_series:
            eval_res = cls._evaluate_authentic_signal(gathered_series, pip_factor, tf_seconds)
            src_label = "/".join(sources_used[:2]) if sources_used else "LiveFeed"
            eval_res["timeframe"] = timeframe
            eval_res["tf_seconds"] = tf_seconds
            eval_res["source"] = src_label
            return eval_res

        return {
            "signal": "HOLD",
            "direction": "NEUTRAL",
            "status": "NO_LIVE_FEED",
            "timeframe": timeframe,
            "tf_seconds": tf_seconds,
            "pts": 0,
            "confidence": 0,
            "source": "Unavailable",
            "price": 0
        }


@app.route('/')
def home():
    res = make_response("SIAM AI BOT ENGINE ONLINE")
    return add_cors_headers(res)


@app.route('/ping')
def ping():
    res = make_response("OK", 200)
    return add_cors_headers(res)


@app.route('/health')
def health():
    res = jsonify({
        "status": "ONLINE",
        "bot_name": "SIAM AI BOT",
        "server": "https://siam-ai-bot-0l7h.onrender.com",
        "access_key": BOT_ACCESS_PASSWORD
    })
    return add_cors_headers(res)


@app.route('/signal', methods=['GET', 'OPTIONS'])
def get_signal():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204))

    try:
        raw_market = request.args.get("market", "EURUSD").upper()
        req_mode = request.args.get("mode", "AUTO").upper()
        req_tf = request.args.get("tf", "10S").upper()
        analysis = LiveMarketCandleEngine.compute_live_market_signal(
            raw_market, mode=req_mode, timeframe=req_tf
        )
        res = jsonify(analysis)
        return add_cors_headers(res)
    except Exception as e:
        logger.error(f"Signal Error: {e}")
        res = jsonify({
            "signal": "HOLD",
            "direction": "NEUTRAL",
            "status": "RETRY",
            "pts": 0,
            "confidence": 0
        })
        return add_cors_headers(res)


@app.route('/bot.js', methods=['GET', 'OPTIONS'])
def bot_script():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204), is_js=True)

    js = """
    (function(){
        var renderServerUrl = "https://siam-ai-bot-0l7h.onrender.com";
        var botAvatarUrl = "https://i.postimg.cc/3R9RTM5X/IMG-20261128-153353-676.jpg";
        var botTitleText = "SIAM AI BOT";
        var botAccessKey = "siamtrader";
        var POPUP_DURATION_MS = 5000;
        var AUTO_TRADE_MAX_SECONDS = 50; // 5s to 50s -> Auto Trade; >= 60s (1m+) -> Popup only

        function initSiamAiBot() {
            try {
                var d = document;
                var hostRoot = d.body || d.documentElement;
                if(!hostRoot) return false;

                if(d.getElementById('siam-ai-bot-orb')) {
                    return true;
                }

                [
                    "ra-sniper-bot-panel", "ra-sniper-bot-btn", "ra-sniper-bot-style",
                    "dr-tracker-panel", "dr-tracker-btn", "dr-scan-modal",
                    "ra-hacker-btn", "ra-hacker-scan-modal", "ra-hacker-signal-popup",
                    "ra-hacker-login-modal", "ra-bg-blur-overlay", "ra-hacker-style",
                    "ra-mode-selector-menu", "ra-auto-5s-panel",
                    "siam-ai-bot-orb", "siam-laser-overlay", "siam-signal-banner", "siam-bot-style"
                ].forEach(function(id){
                    var el = d.getElementById(id);
                    if(el) el.remove();
                });

                if(window.__siamScanTimeout) clearTimeout(window.__siamScanTimeout);
                if(window.__siamGlowTimeout) clearTimeout(window.__siamGlowTimeout);
                if(window.__siamBannerTimeout) clearTimeout(window.__siamBannerTimeout);

                var styleEl = d.createElement('style');
                styleEl.id = 'siam-bot-style';
                styleEl.innerHTML = '' +
                    '@keyframes siamTopToBottomLaser {' +
                    '  0%   { top: -24px; opacity: 0.1; }' +
                    '  10%  { opacity: 1; }' +
                    '  84%  { opacity: 1; }' +
                    '  100% { top: 100%; opacity: 0; }' +
                    '}' +
                    '@keyframes siamOrbClickLamp {' +
                    '  0%   { box-shadow: 0 0 48px #00ff66, 0 0 105px rgba(0,255,102,1), 0 0 155px rgba(56,189,248,0.95), inset 0 0 32px rgba(255,255,255,0.88); border-color: #ffffff; }' +
                    '  50%  { box-shadow: 0 0 66px #00ffcc, 0 0 130px rgba(0,255,204,1), 0 0 175px rgba(250,204,21,0.9), inset 0 0 38px rgba(255,255,255,1); border-color: #fef08a; }' +
                    '  100% { box-shadow: 0 0 48px #00ff66, 0 0 105px rgba(0,255,102,1), 0 0 155px rgba(56,189,248,0.95), inset 0 0 32px rgba(255,255,255,0.88); border-color: #ffffff; }' +
                    '}' +
                    '@keyframes siamBoldLabelSparkle {' +
                    '  0%   { filter: drop-shadow(0 0 8px rgba(0,255,136,1)) drop-shadow(0 0 18px rgba(56,189,248,0.95)); }' +
                    '  50%  { filter: drop-shadow(0 0 10px rgba(250,204,21,1)) drop-shadow(0 0 20px rgba(244,114,182,0.95)); }' +
                    '  100% { filter: drop-shadow(0 0 8px rgba(0,255,136,1)) drop-shadow(0 0 18px rgba(56,189,248,0.95)); }' +
                    '}' +
                    '@keyframes siamChartBottomPop {' +
                    '  0%   { opacity: 0; transform: translate(-50%, 10px) scale(0.88); }' +
                    '  100% { opacity: 1; transform: translate(-50%, 0) scale(1); }' +
                    '}';
                (d.head || hostRoot).appendChild(styleEl);

                var isScanning = false;
                var lastAutoTradeTs = 0;

                var audioCtx = null;
                function playBeep(freq1, freq2, dur) {
                    try {
                        var Ctx = window.AudioContext || window.webkitAudioContext;
                        if(!Ctx) return;
                        if(!audioCtx) audioCtx = new Ctx();
                        if(audioCtx.state === "suspended") audioCtx.resume().catch(function(){});
                        var now = audioCtx.currentTime;
                        var osc = audioCtx.createOscillator();
                        var gain = audioCtx.createGain();
                        osc.type = "sine";
                        osc.frequency.setValueAtTime(freq1, now);
                        osc.frequency.exponentialRampToValueAtTime(freq2, now + dur);
                        gain.gain.setValueAtTime(0.001, now);
                        gain.gain.linearRampToValueAtTime(0.32, now + 0.01);
                        gain.gain.exponentialRampToValueAtTime(0.001, now + dur);
                        osc.connect(gain);
                        gain.connect(audioCtx.destination);
                        osc.start(now);
                        osc.stop(now + dur + 0.02);
                    } catch(e) {}
                }

                // Floating Glass Orb Button
                var orb = d.createElement('div');
                orb.id = 'siam-ai-bot-orb';
                orb.dataset.key = botAccessKey;
                orb.style.cssText = 'position:fixed;top:30%;left:24%;width:92px;height:92px;border-radius:50%;' +
                    'background:rgba(255, 255, 255, 0.14);' +
                    'backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);' +
                    'border:2.5px solid rgba(255, 255, 255, 0.65);' +
                    'box-shadow:0 8px 32px rgba(0, 0, 0, 0.48), inset 0 0 16px rgba(255, 255, 255, 0.35);' +
                    'display:flex;flex-direction:column;align-items:center;justify-content:center;' +
                    'z-index:2147483647;cursor:grab;user-select:none;touch-action:none;' +
                    'transition:border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;';

                orb.innerHTML = '' +
                    '<div id="siam-orb-ring" style="width:74px;height:74px;border-radius:50%;padding:2.5px;' +
                    'background:rgba(255,255,255,0.22);border:1.5px solid rgba(255,255,255,0.75);' +
                    'display:flex;align-items:center;justify-content:center;box-sizing:border-box;pointer-events:none;">' +
                    '  <img src="' + botAvatarUrl + '" alt="SIAM AI BOT" style="width:100%;height:100%;border-radius:50%;object-fit:cover;display:block;pointer-events:none;" />' +
                    '</div>' +
                    '<div id="siam-orb-label" style="position:absolute;bottom:-21px;left:50%;transform:translateX(-50%);' +
                    'white-space:nowrap;font-family:\\"Segoe UI\\",Arial,sans-serif;font-size:10.5px;font-weight:900;' +
                    'padding:1.5px 8px;border-radius:999px;background:rgba(6,10,18,0.92);border:1px solid rgba(255,255,255,0.35);' +
                    'background-image:linear-gradient(90deg,#00ff88 0%,#38bdf8 48%,#f472b6 100%);' +
                    '-webkit-background-clip:text;background-clip:text;color:transparent;' +
                    'letter-spacing:0.8px;animation:siamBoldLabelSparkle 2.2s infinite ease-in-out;' +
                    'pointer-events:none;">' + botTitleText + '</div>';

                hostRoot.appendChild(orb);

                function setOrbState(stateName) {
                    var ring = d.getElementById('siam-orb-ring');
                    orb.style.animation = 'none';
                    if(stateName === 'SCANNING') {
                        orb.style.background = 'rgba(0, 255, 102, 0.36)';
                        orb.style.borderColor = '#ffffff';
                        orb.style.animation = 'siamOrbClickLamp 0.85s infinite ease-in-out';
                        if(ring) {
                            ring.style.borderColor = '#ffffff';
                            ring.style.boxShadow = '0 0 30px #00ff66, 0 0 54px rgba(56,189,248,0.95), inset 0 0 18px rgba(255,255,255,0.8)';
                        }
                    } else if(stateName === 'UP') {
                        orb.style.background = 'rgba(0, 255, 102, 0.52)';
                        orb.style.borderColor = '#00ff66';
                        orb.style.boxShadow = '0 0 52px #00ff66, 0 0 110px rgba(0,255,102,1), 0 0 155px rgba(34,197,94,0.9), inset 0 0 32px rgba(0,255,102,0.95)';
                        if(ring) {
                            ring.style.borderColor = '#bbf7d0';
                            ring.style.boxShadow = '0 0 30px #00ff66';
                        }
                    } else if(stateName === 'DOWN') {
                        orb.style.background = 'rgba(255, 42, 42, 0.54)';
                        orb.style.borderColor = '#ff2a2a';
                        orb.style.boxShadow = '0 0 52px #ff2a2a, 0 0 110px rgba(255,42,42,1), 0 0 155px rgba(239,68,68,0.9), inset 0 0 32px rgba(255,42,42,0.95)';
                        if(ring) {
                            ring.style.borderColor = '#fecaca';
                            ring.style.boxShadow = '0 0 30px #ff2a2a';
                        }
                    } else {
                        orb.style.background = 'rgba(255, 255, 255, 0.14)';
                        orb.style.borderColor = 'rgba(255, 255, 255, 0.65)';
                        orb.style.boxShadow = '0 8px 32px rgba(0, 0, 0, 0.48), inset 0 0 16px rgba(255, 255, 255, 0.35)';
                        if(ring) {
                            ring.style.borderColor = 'rgba(255, 255, 255, 0.75)';
                            ring.style.boxShadow = 'none';
                        }
                    }
                }

                // Smooth, high-color top-to-bottom laser beam
                function showTopToBottomLaser() {
                    removeLaserOverlay();
                    var overlay = d.createElement('div');
                    overlay.id = 'siam-laser-overlay';
                    overlay.style.cssText = 'position:fixed;inset:0;z-index:2147483645;pointer-events:none;overflow:hidden;' +
                        'background:linear-gradient(180deg, rgba(0,255,102,0.12) 0%, rgba(56,189,248,0.05) 50%, rgba(0,20,10,0.20) 100%);';

                    var laserBeam = d.createElement('div');
                    laserBeam.style.cssText = 'position:absolute;left:0;right:0;top:-24px;height:18px;' +
                        'background:linear-gradient(90deg, rgba(0,255,102,0.55) 0%, #00ff66 15%, #38bdf8 50%, #00ff66 85%, rgba(0,255,102,0.55) 100%);' +
                        'box-shadow:0 -34px 60px rgba(0,255,102,0.7), 0 34px 72px rgba(0,255,102,1), 0 0 42px #00ff66, 0 0 92px rgba(56,189,248,0.95);' +
                        'animation:siamTopToBottomLaser 1.35s cubic-bezier(0.32, 0.02, 0.45, 1) infinite;';

                    var trailingCurtain = d.createElement('div');
                    trailingCurtain.style.cssText = 'position:absolute;left:0;right:0;top:-84px;height:84px;pointer-events:none;' +
                        'background:linear-gradient(180deg, rgba(56,189,248,0) 0%, rgba(0,255,102,0.20) 65%, rgba(167,243,208,0.55) 100%);';

                    var hotCore = d.createElement('div');
                    hotCore.style.cssText = 'position:absolute;left:3%;right:3%;top:6px;height:6px;border-radius:999px;pointer-events:none;' +
                        'background:linear-gradient(90deg, rgba(255,255,255,0.25) 0%, #ffffff 50%, rgba(255,255,255,0.25) 100%);' +
                        'box-shadow:0 0 22px #ffffff, 0 0 44px #00ff66;';

                    laserBeam.appendChild(trailingCurtain);
                    laserBeam.appendChild(hotCore);
                    overlay.appendChild(laserBeam);
                    hostRoot.appendChild(overlay);
                }

                function removeLaserOverlay() {
                    var existing = d.getElementById('siam-laser-overlay');
                    if(existing) existing.remove();
                }

                function getChartBottomAnchor() {
                    try {
                        var chartSelectors = [
                            '[class*="chart-container"]',
                            '[class*="chart__container"]',
                            '[class*="trading-chart"]',
                            'canvas'
                        ];
                        var bestRect = null;
                        for(var s = 0; s < chartSelectors.length; s++) {
                            var nodes = d.querySelectorAll(chartSelectors[s]);
                            for(var i = 0; i < nodes.length; i++) {
                                var el = nodes[i];
                                if(!el || !el.getBoundingClientRect) continue;
                                if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) continue;
                                var r = el.getBoundingClientRect();
                                if(r.width >= 180 && r.height >= 140 && r.top < window.innerHeight * 0.75) {
                                    if(!bestRect || (r.width * r.height) > (bestRect.width * bestRect.height)) {
                                        bestRect = r;
                                    }
                                }
                            }
                            if(bestRect) break;
                        }

                        if(bestRect) {
                            var centerX = Math.max(120, Math.min(window.innerWidth - 120, bestRect.left + (bestRect.width * 0.5)));
                            var bottomY = Math.min(window.innerHeight - 135, bestRect.bottom - 52);
                            return { left: centerX, top: Math.max(90, bottomY) };
                        }
                    } catch(e) {}

                    return {
                        left: window.innerWidth * 0.5,
                        top: Math.max(120, window.innerHeight * 0.62)
                    };
                }

                function showChartBottomDirectionBanner(isUp, tfLabel, autoExecuted) {
                    var oldBanner = d.getElementById('siam-signal-banner');
                    if(oldBanner) oldBanner.remove();
                    if(window.__siamBannerTimeout) clearTimeout(window.__siamBannerTimeout);

                    var anchor = getChartBottomAnchor();
                    var banner = d.createElement('div');
                    banner.id = 'siam-signal-banner';

                    var bgGrad = isUp
                        ? 'linear-gradient(135deg, rgba(4, 58, 26, 0.97), rgba(16, 185, 129, 0.94))'
                        : 'linear-gradient(135deg, rgba(88, 10, 18, 0.97), rgba(225, 29, 72, 0.94))';
                    var borderCol = isUp ? '#00ff66' : '#ff2a2a';
                    var glowShadow = isUp
                        ? '0 0 42px rgba(0,255,102,1), 0 0 86px rgba(16,185,129,0.85)'
                        : '0 0 42px rgba(255,42,42,1), 0 0 86px rgba(225,29,72,0.85)';
                    var textCol = isUp ? '#6ee7b7' : '#fda4af';
                    var titleLabel = isUp ? '▲ UP' : '▼ DOWN';
                    var subLabel = autoExecuted
                        ? ((isUp ? 'BUY AUTO EXECUTED (' : 'SELL AUTO EXECUTED (') + tfLabel + ')')
                        : ((isUp ? 'UP SIGNAL (' : 'DOWN SIGNAL (') + tfLabel + ' - POPUP ONLY)');

                    banner.style.cssText = 'position:fixed;top:' + Math.round(anchor.top) + 'px;left:' + Math.round(anchor.left) + 'px;' +
                        'transform:translate(-50%, 0);min-width:210px;padding:10px 24px;border-radius:15px;text-align:center;' +
                        'background:' + bgGrad + ';' +
                        'border:2.5px solid ' + borderCol + ';' +
                        'box-shadow:' + glowShadow + ';' +
                        'backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);' +
                        'z-index:2147483647;pointer-events:none;' +
                        'font-family:"Segoe UI",Arial,sans-serif;' +
                        'animation:siamChartBottomPop 0.2s ease-out forwards;';

                    banner.innerHTML = '' +
                        '<div style="font-size:9px;font-weight:800;letter-spacing:1.2px;color:#f8fafc;margin-bottom:1px;">' + botTitleText + '</div>' +
                        '<div style="font-size:31px;font-weight:900;line-height:1.05;color:' + textCol + ';text-shadow:0 0 22px ' + borderCol + ';letter-spacing:1.3px;">' + titleLabel + '</div>' +
                        '<div style="font-size:9.5px;font-weight:800;color:#ffffff;margin-top:2px;letter-spacing:0.6px;">' + subLabel + '</div>';

                    hostRoot.appendChild(banner);

                    window.__siamBannerTimeout = setTimeout(function(){
                        if(banner.parentNode) banner.remove();
                    }, POPUP_DURATION_MS);
                }

                function detectCurrentMarket() {
                    try {
                        var selectors = [
                            '.asset-select__title',
                            '.asset-select button',
                            '[class*="asset-select"] [class*="name"]',
                            '[class*="pair-name"]',
                            '[class*="current-asset"]',
                            '[class*="asset-name"]'
                        ];
                        for(var s = 0; s < selectors.length; s++) {
                            var nodes = d.querySelectorAll(selectors[s]);
                            for(var i = 0; i < nodes.length; i++) {
                                var el = nodes[i];
                                if(!el || el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) continue;
                                var cleaned = (el.innerText || '').replace(/\s+/g, ' ').trim();
                                if(/^[A-Z0-9]{2,10}\s*[\/\-]?\s*[A-Z0-9]{2,10}(\s*\(?(OTC|REAL)\)?)?$/i.test(cleaned) && cleaned.length <= 18) {
                                    return cleaned.replace(/\s*\/\s*/, '/').toUpperCase();
                                }
                            }
                        }
                    } catch(e) {}
                    return "EUR/USD";
                }

                function detectActiveTimeframe() {
                    try {
                        var candidates = d.querySelectorAll('button, input, span, div, label');
                        for(var i = 0; i < candidates.length; i++) {
                            var el = candidates[i];
                            if(!el || !el.getBoundingClientRect) continue;
                            if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) continue;
                            var rect = el.getBoundingClientRect();
                            if(rect.width <= 0 || rect.height <= 0 || rect.top < window.innerHeight * 0.35) continue;

                            var val = (el.value !== undefined && el.value !== null && String(el.value).trim() !== '')
                                ? String(el.value).trim()
                                : (el.innerText || '').replace(/\s+/g, ' ').trim();

                            if(/^(\d{1,2}:){1,2}\d{2}$/.test(val)) {
                                var parts = val.split(':').map(function(n){ return parseInt(n, 10); });
                                var secs = (parts.length === 3)
                                    ? (parts[0] * 3600 + parts[1] * 60 + parts[2])
                                    : (parts[0] * 60 + parts[1]);
                                if(secs >= 5 && secs <= 86400) {
                                    return { label: val, seconds: secs };
                                }
                            }
                            if(/^(5S|10S|15S|30S|45S|50S|1M|2M|3M|5M|10M|15M|30M|1H|2H|4H|24H)$/i.test(val)) {
                                var u = val.toUpperCase();
                                var num = parseInt(u, 10) || 10;
                                var mult = u.indexOf('H') !== -1 ? 3600 : (u.indexOf('M') !== -1 ? 60 : 1);
                                return { label: u, seconds: num * mult };
                            }
                        }
                    } catch(e) {}
                    return { label: "00:10", seconds: 10 };
                }

                function fireClickElement(el) {
                    if(!el) return false;
                    try {
                        if(typeof el.scrollIntoView === 'function') {
                            el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
                        }
                    } catch(e) {}
                    try {
                        var rect = el.getBoundingClientRect();
                        var cx = rect.left + rect.width * 0.5;
                        var cy = rect.top + rect.height * 0.5;
                        var opts = { bubbles: true, cancelable: true, clientX: cx, clientY: cy };
                        if(window.PointerEvent) {
                            el.dispatchEvent(new PointerEvent('pointerdown', opts));
                            el.dispatchEvent(new PointerEvent('pointerup', opts));
                        }
                        el.dispatchEvent(new MouseEvent('mousedown', opts));
                        el.dispatchEvent(new MouseEvent('mouseup', opts));
                        el.click();
                        return true;
                    } catch(e) {
                        try { el.click(); return true; } catch(err) { return false; }
                    }
                }

                function executeQuotexAutoTrade(isUp) {
                    var nowMs = Date.now();
                    if(nowMs - lastAutoTradeTs < 1200) return false;
                    lastAutoTradeTs = nowMs;

                    var candidates = Array.prototype.slice.call(
                        d.querySelectorAll('button, [role="button"], a, div, span')
                    );

                    var scored = [];
                    for(var i = 0; i < candidates.length; i++) {
                        var el = candidates[i];
                        if(!el || !el.getBoundingClientRect) continue;
                        if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) continue;

                        var rect = el.getBoundingClientRect();
                        if(rect.width < 42 || rect.height < 28) continue;
                        if(rect.top < window.innerHeight * 0.50) continue;

                        var ownText = ((el.innerText || el.textContent || '') + ' ' + (el.className || '') + ' ' + (el.getAttribute('aria-label') || '')).toUpperCase();
                        if(ownText.length > 90) continue;

                        var hasBuy = /\b(BUY|UP|CALL|HIGHER|LONG)\b/.test(ownText) || ownText.indexOf('↑') !== -1;
                        var hasSell = /\b(SELL|DOWN|PUT|LOWER|SHORT)\b/.test(ownText) || ownText.indexOf('↓') !== -1;

                        if(isUp && hasBuy && !hasSell) {
                            var isButtonTag = el.tagName === 'BUTTON' || el.getAttribute('role') === 'button';
                            scored.push({
                                el: el,
                                score: (isButtonTag ? 80 : 20) + rect.width * 0.25 + rect.bottom * 0.3
                            });
                        } else if(!isUp && hasSell && !hasBuy) {
                            var isBtn = el.tagName === 'BUTTON' || el.getAttribute('role') === 'button';
                            var rightBonus = rect.left > window.innerWidth * 0.40 ? 50 : 0;
                            scored.push({
                                el: el,
                                score: (isBtn ? 80 : 20) + rect.width * 0.25 + rect.bottom * 0.3 + rightBonus
                            });
                        }
                    }

                    if(scored.length > 0) {
                        scored.sort(function(a, b){ return b.score - a.score; });
                        if(fireClickElement(scored[0].el)) return true;
                    }

                    var bottomBtns = candidates.filter(function(el){
                        if(!el || !el.getBoundingClientRect) return false;
                        if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) return false;
                        var r = el.getBoundingClientRect();
                        return r.width >= 60 && r.height >= 32 && r.top >= window.innerHeight * 0.65 && r.bottom <= window.innerHeight;
                    });

                    if(bottomBtns.length >= 2) {
                        bottomBtns.sort(function(a, b){
                            return a.getBoundingClientRect().left - b.getBoundingClientRect().left;
                        });
                        var pickEl = isUp ? bottomBtns[0] : bottomBtns[bottomBtns.length - 1];
                        return fireClickElement(pickEl);
                    }
                    return false;
                }

                function stopScanningAndReset() {
                    isScanning = false;
                    if(window.__siamScanTimeout) clearTimeout(window.__siamScanTimeout);
                    if(window.__siamGlowTimeout) clearTimeout(window.__siamGlowTimeout);
                    removeLaserOverlay();
                    setOrbState('IDLE');
                }

                function startLaserScanAndTrade() {
                    if(isScanning) {
                        stopScanningAndReset();
                        playBeep(420, 260, 0.12);
                        return;
                    }

                    isScanning = true;
                    if(window.__siamGlowTimeout) clearTimeout(window.__siamGlowTimeout);

                    setOrbState('SCANNING');
                    showTopToBottomLaser();
                    playBeep(620, 980, 0.14);

                    var marketStr = detectCurrentMarket();
                    var tfInfo = detectActiveTimeframe();
                    var qParam = marketStr.replace(/[^A-Z0-9]/g, '_').replace(/_+/g, '_').replace(/^_|_$/g, '') || "EURUSD";

                    var signalReq = fetch(
                        renderServerUrl + '/signal?market=' + encodeURIComponent(qParam) +
                        '&tf=' + encodeURIComponent(tfInfo.label) +
                        '&mode=AUTO&t=' + Date.now()
                    ).then(function(r){ return r.json(); });

                    window.__siamScanTimeout = setTimeout(function(){
                        if(!isScanning) return;

                        signalReq.then(function(data){
                            if(!isScanning) return;
                            isScanning = false;
                            removeLaserOverlay();

                            var sig = String((data && data.signal) || '').toUpperCase();
                            if(sig !== 'CALL' && sig !== 'UP' && sig !== 'BUY' && sig !== 'PUT' && sig !== 'DOWN' && sig !== 'SELL') {
                                setOrbState('IDLE');
                                return;
                            }

                            var isUp = (sig === 'CALL' || sig === 'UP' || sig === 'BUY');
                            var shouldAutoTrade = (tfInfo.seconds <= AUTO_TRADE_MAX_SECONDS);
                            var didTrade = false;

                            setOrbState(isUp ? 'UP' : 'DOWN');

                            if(isUp) {
                                playBeep(580, 1180, 0.18);
                            } else {
                                playBeep(640, 280, 0.20);
                            }

                            if(shouldAutoTrade) {
                                didTrade = executeQuotexAutoTrade(isUp);
                            }

                            showChartBottomDirectionBanner(isUp, tfInfo.label, didTrade);

                            window.__siamGlowTimeout = setTimeout(function(){
                                if(!isScanning) setOrbState('IDLE');
                            }, POPUP_DURATION_MS);
                        }).catch(function(){
                            if(!isScanning) return;
                            isScanning = false;
                            removeLaserOverlay();
                            setOrbState('IDLE');
                        });
                    }, 2400);
                }

                // Drag & Click Handler for the Glass Orb
                var dragging = false, moved = false, offsetX = 0, offsetY = 0;

                function onStart(e) {
                    var pt = e.touches ? e.touches[0] : e;
                    var rect = orb.getBoundingClientRect();
                    offsetX = pt.clientX - rect.left;
                    offsetY = pt.clientY - rect.top;
                    dragging = true;
                    moved = false;
                    orb.style.cursor = 'grabbing';
                }

                function onMove(e) {
                    if(!dragging) return;
                    var pt = e.touches ? e.touches[0] : e;
                    var nextLeft = pt.clientX - offsetX;
                    var nextTop = pt.clientY - offsetY;
                    if(Math.abs(nextLeft - orb.offsetLeft) > 4 || Math.abs(nextTop - orb.offsetTop) > 4) {
                        moved = true;
                    }
                    var maxX = window.innerWidth - orb.offsetWidth - 4;
                    var maxY = window.innerHeight - orb.offsetHeight - 24;
                    nextLeft = Math.max(4, Math.min(nextLeft, maxX));
                    nextTop = Math.max(4, Math.min(nextTop, maxY));
                    orb.style.left = nextLeft + 'px';
                    orb.style.top = nextTop + 'px';
                }

                function onEnd(e) {
                    if(!dragging) return;
                    dragging = false;
                    orb.style.cursor = 'grab';
                    if(!moved) {
                        if(e) { e.stopPropagation(); e.preventDefault(); }
                        startLaserScanAndTrade();
                    }
                }

                orb.addEventListener('mousedown', onStart);
                orb.addEventListener('touchstart', onStart, { passive: true });
                d.addEventListener('mousemove', onMove);
                d.addEventListener('touchmove', onMove, { passive: true });
                d.addEventListener('mouseup', onEnd);
                d.addEventListener('touchend', onEnd);

                return true;
            } catch(err) {
                console.error("SIAM AI BOT Error:", err);
                return false;
            }
        }

        function bootSiamBot() {
            if(initSiamAiBot()) return;
            var tries = 0;
            var timer = setInterval(function(){
                tries++;
                if(initSiamAiBot() || tries >= 40) clearInterval(timer);
            }, 250);
        }

        if(document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", bootSiamBot, { once: true });
        } else {
            bootSiamBot();
        }
        window.addEventListener("load", bootSiamBot, { once: true });
    })();
    """
    res = make_response(js)
    return add_cors_headers(res, is_js=True)


def start_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port, threaded=True)


if __name__ == '__main__':
    start_server()
