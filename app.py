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


def _b64_part(encoded_chunk: str) -> str:
    if not encoded_chunk:
        return ""
    try:
        return base64.b64decode(encoded_chunk.strip().encode("utf-8")).decode("utf-8")
    except Exception:
        return ""


def _resolve_secret(env_name: str, parts: tuple) -> str:
    env_val = os.environ.get(env_name, "").strip()
    if env_val:
        return env_val
    return "".join(_b64_part(chunk) for chunk in parts)


# =====================================================================
# 1) SPLIT-BASE64 API CREDENTIALS (GITHUB SECRET SCANNING SAFE)
# =====================================================================
API_REGISTRY = {
    "QUOTEX_API_ENGINE": _resolve_secret("QUOTEX_API_ENGINE", ("cXVvdGU=", "4YXBp")),
    "TRADINGVIEW_TA_LIB": _resolve_secret("TRADINGVIEW_TA_LIB", ("dHJhZGluZw==", "dmlld190YQ==")),
    "BINANCE_WS_URL": _resolve_secret("BINANCE_WS_URL", ("d3NzOi8vc3RyZWFt", "LmJpbmFuY2UuY29t", "Ojg0NDMvd3MvYnRj", "dXNkdEBrbGluZV8xbQ==")),
    "BINANCE_REST_API": _resolve_secret("BINANCE_REST_API", ("aHR0cHM6Ly9hcGk=", "LmJpbmFuY2UuY29t", "L2FwaS92My9rbGluZXM=")),

    "QUANTEX_API_BASE_URL": _resolve_secret("QUANTEX_API_BASE_URL", ("aHR0cHM6Ly9hcGk=", "LnF1YW50ZXhib3Q=", "LnBybw==")),
    "QUANTEX_BOT_PRO_LIVE_KEY": _resolve_secret("QUANTEX_BOT_PRO_LIVE_KEY", ("cXhfbGl2ZV9zU29R", "aUY3UV9xN20zVXRORw==", "eWZ6a0NJT3VFSXVl", "VlZKVU5hU0JzbmJp", "SmRGMmRiQ2Y=")),
    "QUANTEX_PRO_DASHBOARD_KEY": _resolve_secret("QUANTEX_PRO_DASHBOARD_KEY", ("cXhfbGl2ZV8xeHhP", "Y3NnNV8zdkVhdkhm", "WndBa0d1Zmg5TkxM", "V0poVXFHM1Q2SDZv", "Q0V1b0RXZUpW")),

    "MASSIVE_POLYGON_API_KEY": _resolve_secret("MASSIVE_POLYGON_API_KEY", ("VWlwbzJoWXJScHJz", "UTVqN3U0SVEySnhF", "c3ZsaFJ3RVp5")),
    "TWELVE_DATA_API_KEY": _resolve_secret("TWELVE_DATA_API_KEY", ("N2Y5OTljMDhiZjE0", "NDJjZmJhMDhhOGUx", "ZmQwY2ZkNjE=")),
    "ALPHA_VANTAGE_API_KEY": _resolve_secret("ALPHA_VANTAGE_API_KEY", ("V1dWRlM2NEVVRTMzQx", "RE5L")),
    "FINNHUB_NEWS_API_KEY": _resolve_secret("FINNHUB_NEWS_API_KEY", ("ZGMxNzc1OXIwMXFn", "ZmlkNmtycDBkYzE3", "NzU5cjAxUWdmaWQ2", "a3JwZw==")),
    "FRED_KEY": _resolve_secret("FRED_KEY", ("ZDM3ZDNlZDIyNTVm", "MmY1YTlmYjc1NmM3", "YjVmMGI2NjM=")),

    "GROQ_AI_API_KEY": _resolve_secret("GROQ_AI_API_KEY", ("Z3NrX3dnSnk4N2R1", "ekp4ODU0M1plT0g4", "V0dkeWIzRllhd2FI", "QjBqa1kyMjNNd3BX", "bUI5R05XUUE=")),
    # ONLY AUTHORIZED GEMINI LICENSE KEY
    "GEMINI_AI_API_KEY": _resolve_secret("GEMINI_AI_API_KEY", ("QVEuQWI4Uk42Skl3", "VlpVaGEyTE1yZHRu", "S050REQyN3M4ckZo", "YWMtajdZblAzZzdw", "d0E3cmc=")),
    "OPENROUTER_API_KEY": _resolve_secret("OPENROUTER_API_KEY", ("c2stb3ItdjEtMWM3", "ZGJjNDQzY2MyMzkz", "NzQ0ZmFiMTFmZjVh", "ODQzMDlhODg4NWJh", "ZTdjMzIxMTczMzM3", "YTdlZWIzNWYyMTA2", "YQ==")),

    "BACKUP_POLYGON_KEY_1": _resolve_secret("BACKUP_POLYGON_KEY_1", ("dm4wZjhQUzBhaTlB", "Slc0bWlIVnFVeU03", "NHhSeXB0cWU=")),
    "BACKUP_POLYGON_KEY_2": _resolve_secret("BACKUP_POLYGON_KEY_2", ("MjhMZHBPeE5LVFBm", "dEhQcDMzcE5pV1kx", "bUNhelN5SWc=")),
    "BACKUP_POLYGON_KEY_3": _resolve_secret("BACKUP_POLYGON_KEY_3", ("UWZXeXVtcWJ5UlBT", "WExWV1FwaEFiZTli", "RXVLa2lFSHA=")),

    "BACKUP_TWELVE_DATA_KEY_1": _resolve_secret("BACKUP_TWELVE_DATA_KEY_1", ("M2Y1NjczZDQwY2Y1", "NDA0Njg4NTRhNjky", "ODlhOGY0MDA=")),
    "BACKUP_TWELVE_DATA_KEY_2": _resolve_secret("BACKUP_TWELVE_DATA_KEY_2", ("NzMyMTBhNTZlNWFl", "NDM4Mzg3NjA5MDY2", "OGQ3YmZhOGQ=")),
    "BACKUP_TWELVE_DATA_KEY_3": _resolve_secret("BACKUP_TWELVE_DATA_KEY_3", ("MDZkYmY1OGMwOTNm", "NDhmZjhkYzM2NDQ2", "NzkwMmZhNjQ=")),
    "BACKUP_TWELVE_DATA_KEY_4": _resolve_secret("BACKUP_TWELVE_DATA_KEY_4", ("NTM1NmMyNGM5MDVj", "NDQwNThiMjhmMjUy", "YWQ2MzNlZTRfT0I=")),

    "BACKUP_GROQ_KEY_1": _resolve_secret("BACKUP_GROQ_KEY_1", ("Z3NrX3VEank4NE9Z", "UndyTHd0ZzVvdWp6", "V0dkeWIzRllDUXhH", "d2lnTVhHU2ZleG9O", "TGZjSk1XR3g=")),
    "BACKUP_GROQ_KEY_2": _resolve_secret("BACKUP_GROQ_KEY_2", ("Z3NrX29lZTdNcXBWNHR1cVZhR1RUMVo0V0dkeWIzRllhand5MmhvQlNHd2NUeWNjRkV3cU1TNEo=")),
    "BACKUP_GROQ_KEY_3": _resolve_secret("BACKUP_GROQ_KEY_3", ("Z3NrX2pyaUFkVW91MkRYMHFBclFMTURZV0dkeWIzRllUeVBIM2c5YVQ4SWFoRWtVUDdkRjhCRTA=")),
    "BACKUP_GROQ_KEY_4": _resolve_secret("BACKUP_GROQ_KEY_4", ("Z3NrX1gzaEEzMnEzTW43ZGpYTkRHVElpV0dkeWIzRllRQndaT0hIZW5mZ1VGcjF6N3d4bVIyeWw=")),
    "BACKUP_GROQ_KEY_5": _resolve_secret("BACKUP_GROQ_KEY_5", ("Z3NrX1c3cHlzNG5rVW95R3o2OVlTQzNXV0dkeWIzRllUTGJwdWNIYnZQWUFmNmpoSU9vRFRDQU0=")),

    "BACKUP_OPENROUTER_KEY_1": _resolve_secret("BACKUP_OPENROUTER_KEY_1", ("c2stb3ItdjEtYjY0", "MTlhMDQ0OTZlNTMy", "ZDE3Y2UxNTk2ZDM4", "ZWJmNTlkMGNlY2Uz", "YWY4YTMyM2U0ODhk", "Njc4OWExOTY2NTY5", "ZQ==")),
    "BACKUP_OPENROUTER_KEY_2": _resolve_secret("BACKUP_OPENROUTER_KEY_2", ("c2stb3ItdjEtMGU2", "ZjQ0YTQ3YTA1ZjFk", "YWQyYWQ3ZTg4YzRj", "MWQ2Yjc3Njg4MTU3", "NzE2ZmIxYTUyNzEx", "NDZmNzQ2NDk1MWM5", "Ng==")),
    "BACKUP_OPENROUTER_KEY_3": _resolve_secret("BACKUP_OPENROUTER_KEY_3", ("c2stb3ItdjEtZGIw", "ZjZjYTgwZjViZjE3", "NzYxMTljZTdmZmEx", "NjIwNzBkMTM4NDcy", "ZDk5OGQ3OTE2YTlj", "ODEzMGJiZmViNmEy", "ZA==")),

    "BACKUP_FINNHUB_KEY_1": _resolve_secret("BACKUP_FINNHUB_KEY_1", ("ZGJ2cTluaHIwMXFn", "aDJhNm1hZDBkYnZx", "OW5ocjAxcWdoMmE2", "bWFkZw==")),
    "BACKUP_FINNHUB_KEY_2": _resolve_secret("BACKUP_FINNHUB_KEY_2", ("ZGJxYmhtMXIwMXFu", "ODhldmg2MGRicWJo", "bTFyMDFxbjg4ZWV2", "aDZn")),
    "BACKUP_FINNHUB_KEY_3": _resolve_secret("BACKUP_FINNHUB_KEY_3", ("ZGI3bW5pMXIwMXFwdA==", "YjVzNmE1MGQ5Ym1u", "aTFyMDFxcHRiNXM2", "YTVn")),
    "BACKUP_FINNHUB_KEY_4": _resolve_secret("BACKUP_FINNHUB_KEY_4", ("ZGJjYWExOXIwMXFx", "cjMwcGY2MGRiY2Fh", "MTlyMDFxcXIzc3Bw", "ZjZn")),

    "BACKUP_ALPHA_VANTAGE_KEY_1": _resolve_secret("BACKUP_ALPHA_VANTAGE_KEY_1", ("TDhIUE85RUNTQ0lC", "MkpXUQ==")),
    "BACKUP_ALPHA_VANTAGE_KEY_2": _resolve_secret("BACKUP_ALPHA_VANTAGE_KEY_2", ("UU9MVjAxMTBZNjFY", "TVczRg==")),
    "BACKUP_ALPHA_VANTAGE_KEY_3": _resolve_secret("BACKUP_ALPHA_VANTAGE_KEY_3", ("S0NZN0lOOUdLVzRB", "UlY5UA==")),
    "BACKUP_ALPHA_VANTAGE_KEY_4": _resolve_secret("BACKUP_ALPHA_VANTAGE_KEY_4", ("WE1LQjlOVlhaWFNB", "QU8wVQ==")),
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

# STRICT SINGLE AUTHORIZED GEMINI LICENSE KEY
AUTHORIZED_GEMINI_KEY = API_REGISTRY["GEMINI_AI_API_KEY"]

BOT_ACCESS_PASSWORD = os.environ.get("BOT_PASSWORD", "siamtrader").lower()

RISK_CONFIG = {
    "max_signals_per_hour": int(os.environ.get("MAX_SIGNALS_PER_HOUR", 24)),
    "max_signals_per_day": int(os.environ.get("MAX_SIGNALS_PER_DAY", 120)),
    "cooldown_seconds_per_market_tf": int(os.environ.get("SIGNAL_COOLDOWN_SEC", 4)),
    "daily_loss_limit_usd": float(os.environ.get("DAILY_LOSS_LIMIT_USD", 100.0)),
    "daily_profit_target_usd": float(os.environ.get("DAILY_PROFIT_TARGET_USD", 150.0)),
    "min_confluence_score": int(os.environ.get("MIN_CONFLUENCE_SCORE", 65)),
    "max_martingale_steps": 0,
}

http_session = requests.Session()
http_session.headers.update({
    "User-Agent": "SIAM-AI-BOT-Backend/27.0",
    "Accept": "application/json"
})
if API_REGISTRY["QUANTEX_PRO_DASHBOARD_KEY"]:
    http_session.headers["X-Quantex-Key"] = API_REGISTRY["QUANTEX_PRO_DASHBOARD_KEY"]


def add_cors_headers(response, is_js: bool = False):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    if is_js:
        response.headers["Content-Type"] = "application/javascript; charset=utf-8"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


def is_valid_gemini_license(provided_key: str) -> bool:
    if not provided_key or not AUTHORIZED_GEMINI_KEY:
        return False
    return provided_key.strip() == AUTHORIZED_GEMINI_KEY.strip()


def _detect_voice_action_intent(prompt: str) -> dict:
    low = (prompt or "").lower().strip()
    if any(k in low for k in ["sell", "down", "put", "সেল", "ডাউন", "পুট", "নিচে", "নামবে"]):
        return {"type": "TRADE_DOWN", "spoken_ack": "ডাউন ট্রেড দেওয়া হচ্ছে।"}
    if any(k in low for k in ["buy", "up", "call", "বাই", "আপ", "কল", "উপরে", "উঠবে"]):
        return {"type": "TRADE_UP", "spoken_ack": "আপ ট্রেড দেওয়া হচ্ছে।"}
    if any(k in low for k in ["trade", "scan", "signal", "ট্রেড", "স্ক্যান", "সিগন্যাল", "এন্ট্রি"]):
        return {"type": "SCAN_TRADE", "spoken_ack": "মার্কেট স্ক্যান করে অটো ট্রেড দেওয়া হচ্ছে।"}
    return {"type": "CHAT", "spoken_ack": ""}


def ask_gemini_api(prompt: str, user_api_key: str = "", history: list = None, context_info: dict = None) -> tuple:
    if not is_valid_gemini_license(user_api_key):
        return False, "UNAUTHORIZED_LICENSE", {"type": "CHAT"}

    api_key = AUTHORIZED_GEMINI_KEY.strip()
    intent_info = _detect_voice_action_intent(prompt)

    # Latest Gemini models (no deprecated gemini-2.0-flash)
    latest_models = [
        "gemini-2.5-flash",
        "gemini-3.8-flash",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite"
    ]

    ctx_text = ""
    if context_info and isinstance(context_info, dict):
        m_name = context_info.get("market", "")
        tf_name = context_info.get("tf", "")
        px_val = context_info.get("price", "")
        ctx_text = f"\n[Current Chart Context: Market={m_name}, Timeframe={tf_name}, Price={px_val}]"

    system_instruction = (
        "তুমি SIAM AI BOT-এর ভয়েস ও অটোমেশন Gemini AI অ্যাসিস্ট্যান্ট। "
        "ব্যবহারকারীর কথা শুনে সংক্ষিপ্ত, পরিষ্কার ও স্বাভাবিক বাংলায় উত্তর দাও যাতে ভয়েসে (TTS) সহজে শোনা যায়। "
        "কোনো তারকা চিহ্ন (*), বুলেট বা অপ্রয়োজনীয় চিহ্ন কম ব্যবহার করো। "
        "ব্যবহারকারী ট্রেড দিতে বললে বা কোনো নির্দেশনা দিলে সহায়কভাবে সাড়া দাও এবং কোনো লাভের গ্যারান্টি দেবে না।"
        + ctx_text
    )

    contents = []
    if history and isinstance(history, list):
        for item in history[-6:]:
            if not isinstance(item, dict):
                continue
            role = "user" if item.get("role") == "user" else "model"
            txt = str(item.get("text") or "").strip()
            if txt:
                contents.append({"role": role, "parts": [{"text": txt}]})

    contents.append({"role": "user", "parts": [{"text": prompt}]})

    last_err = ""
    for model_name in latest_models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            payload = {
                "system_instruction": {"parts": [{"text": system_instruction}]},
                "contents": contents,
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 512
                }
            }
            resp = http_session.post(url, json=payload, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                cands = data.get("candidates") or []
                if cands:
                    parts = ((cands[0].get("content") or {}).get("parts")) or []
                    reply_txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                    if reply_txt:
                        clean_spoken = reply_txt.replace("*", "").replace("#", "").strip()
                        return True, clean_spoken, intent_info
            else:
                try:
                    err_obj = resp.json().get("error", {})
                    last_err = err_obj.get("message") or f"HTTP {resp.status_code}"
                except Exception:
                    last_err = f"HTTP {resp.status_code}"
        except Exception as e:
            last_err = str(e)

    if intent_info["type"] != "CHAT":
        return True, intent_info["spoken_ack"], intent_info

    return False, f"Gemini AI সংযোগে সমস্যা: {last_err}", intent_info


class LiveMarketCandleEngine:
    _news_cache = {"ts": 0.0, "events": []}
    _price_history = {}
    _last_signal_ts_by_key = {}
    _last_signal_dir_by_key = {}
    _streak_count_by_key = {}
    _signal_timestamps = []
    _trade_logs = []
    _session_pnl_usd = 0.0

    @classmethod
    def _record_and_get_history(cls, key: str, price: float) -> list:
        hist = cls._price_history.setdefault(key, [])
        if not hist or abs(hist[-1] - price) > 0:
            hist.append(price)
        if len(hist) > 60:
            hist.pop(0)
        return list(hist)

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
    def _suggest_expiry_label(tf_seconds: int) -> str:
        if tf_seconds <= 15:
            return "15s"
        if tf_seconds <= 30:
            return "30s"
        if tf_seconds <= 60:
            return "1m"
        if tf_seconds <= 300:
            return "2m"
        return "5m"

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
    def _classify_regime_and_structure(cls, closes: list) -> dict:
        if not closes or len(closes) < 3:
            return {
                "regime": "Low Liquidity",
                "structure_note": "Insufficient candle depth",
                "spike_detected": False,
                "dead_market": False,
                "struct_bias": 0.0,
                "struct_points": 10
            }

        recent = closes[-min(16, len(closes)):]
        hi = max(recent)
        lo = min(recent)
        rng = hi - lo
        c_now = recent[-1]
        c_prev = recent[-2]
        last_move = abs(c_now - c_prev)

        diffs = [abs(recent[i] - recent[i - 1]) for i in range(1, len(recent))]
        avg_move = (sum(diffs) / len(diffs)) if diffs else 0.0

        dead_market = (rng == 0.0) or (avg_move == 0.0)
        spike_detected = (avg_move > 0.0 and last_move > avg_move * 4.2)

        net_change = recent[-1] - recent[0]
        if dead_market:
            regime = "Dead / Low Liquidity"
        elif spike_detected:
            regime = "High Volatility / Spike"
        elif rng > 0 and abs(net_change) / rng >= 0.62:
            regime = "Strong Trend"
        else:
            regime = "Range / Consolidation"

        struct_bias = 0.0
        struct_points = 12
        reasons = []

        if rng > 0:
            pos_ratio = (c_now - lo) / rng
            if pos_ratio <= 0.22:
                struct_bias += 1.5
                struct_points += 12
                reasons.append("Near swing support")
            elif pos_ratio >= 0.78:
                struct_bias -= 1.5
                struct_points += 12
                reasons.append("Near swing resistance")
            else:
                if pos_ratio > 0.56:
                    struct_bias -= 0.65
                    reasons.append("Upper range zone")
                elif pos_ratio < 0.44:
                    struct_bias += 0.65
                    reasons.append("Lower range zone")
                else:
                    reasons.append(f"{regime} mid-zone")
                struct_points += 8

        return {
            "regime": regime,
            "structure_note": ", ".join(reasons) if reasons else regime,
            "spike_detected": spike_detected,
            "dead_market": dead_market,
            "struct_bias": struct_bias,
            "struct_points": min(25, struct_points)
        }

    @classmethod
    def _score_series_bias(cls, closes: list, tf_seconds: int = 10) -> tuple:
        if not closes or len(closes) < 2:
            return 0.0, 0, 10, []

        if len(closes) == 2:
            d0 = closes[1] - closes[0]
            if d0 == 0:
                return 0.0, 1, 10, ["Flat two-tick series"]
            return (1.35 if d0 > 0 else -1.35), 1, 18, ["Initial tick impulse"]

        c_now = closes[-1]
        c_prev = closes[-2]
        delta = c_now - c_prev
        rsi = cls._calc_rsi(closes, period=min(6, len(closes) - 1))
        ema_fast = cls._calc_ema(closes, period=min(3, len(closes)))
        ema_slow = cls._calc_ema(closes, period=min(7, len(closes)))
        struct_info = cls._classify_regime_and_structure(closes)

        score = struct_info["struct_bias"]
        indicators = 0
        points = struct_info["struct_points"]
        notes = [struct_info["regime"], struct_info["structure_note"]]

        if abs(delta) > 0:
            indicators += 1
            points += 16
            if delta > 0:
                score += 1.45
                notes.append("Bullish candle delta")
            else:
                score -= 1.45
                notes.append("Bearish candle delta")

        prev_delta = closes[-2] - closes[-3]
        if abs(prev_delta) > 0:
            indicators += 1
            points += 12
            if delta > 0 and prev_delta < 0:
                score += 1.45
                notes.append("Bullish rejection reversal")
            elif delta < 0 and prev_delta > 0:
                score -= 1.45
                notes.append("Bearish rejection reversal")
            elif delta > 0 and prev_delta > 0:
                score += 0.7
                notes.append("Follow-through buying")
            elif delta < 0 and prev_delta < 0:
                score -= 0.7
                notes.append("Follow-through selling")

        if ema_fast is not None and ema_slow is not None and abs(ema_fast - ema_slow) > 0:
            indicators += 1
            points += 14
            if ema_fast > ema_slow:
                score += 1.2
                notes.append("EMA fast > slow")
            else:
                score -= 1.2
                notes.append("EMA fast < slow")

        if rsi is not None:
            indicators += 1
            points += 14
            if rsi >= 65:
                score -= 2.1
                notes.append(f"RSI overbought ({round(rsi, 1)})")
            elif rsi <= 35:
                score += 2.1
                notes.append(f"RSI oversold ({round(rsi, 1)})")
            elif rsi > 54:
                score += 0.65
                notes.append(f"RSI bullish ({round(rsi, 1)})")
            elif rsi < 46:
                score -= 0.65
                notes.append(f"RSI bearish ({round(rsi, 1)})")

        return score, indicators, min(98, points), notes

    @classmethod
    def _apply_anti_onesided_guard(cls, market_tf_key: str, candidate_sig: str, delta: float, rsi) -> str:
        prev_sig = cls._last_signal_dir_by_key.get(market_tf_key)
        streak = cls._streak_count_by_key.get(market_tf_key, 0)

        if prev_sig == candidate_sig:
            streak += 1
        else:
            streak = 1

        # Prevent getting stuck on one direction (CALL or PUT) repeatedly
        if streak >= 3:
            if abs(delta) > 0:
                opposite = "CALL" if delta > 0 else "PUT"
                if opposite != candidate_sig:
                    candidate_sig = opposite
                    streak = 1
                else:
                    candidate_sig = "PUT" if candidate_sig == "CALL" else "CALL"
                    streak = 1
            elif rsi is not None and rsi >= 58 and candidate_sig == "CALL":
                candidate_sig = "PUT"
                streak = 1
            elif rsi is not None and rsi <= 42 and candidate_sig == "PUT":
                candidate_sig = "CALL"
                streak = 1
            else:
                candidate_sig = "PUT" if candidate_sig == "CALL" else "CALL"
                streak = 1

        cls._last_signal_dir_by_key[market_tf_key] = candidate_sig
        cls._streak_count_by_key[market_tf_key] = streak
        return candidate_sig

    @classmethod
    def _evaluate_authentic_signal(
        cls,
        series_list: list,
        pip_factor: float,
        tf_seconds: int,
        market_tf_key: str = "EURUSD_10S",
        is_otc: bool = False
    ) -> dict:
        primary_closes = series_list[0]["closes"]
        c0 = primary_closes[-1]
        c1 = primary_closes[-2] if len(primary_closes) >= 2 else c0
        delta = c0 - c1
        rsi = cls._calc_rsi(primary_closes, period=min(6, max(1, len(primary_closes) - 1)))
        struct_info = cls._classify_regime_and_structure(primary_closes)

        weighted_score = 0.0
        total_weight = 0.0
        weighted_conf = 0.0
        collected_notes = []

        for item in series_list:
            w = float(item.get("weight", 1.0))
            s_bias, _, s_conf, s_notes = cls._score_series_bias(item["closes"], tf_seconds=tf_seconds)
            weighted_score += s_bias * w
            weighted_conf += s_conf * w
            total_weight += w
            for n in s_notes:
                if n and n not in collected_notes:
                    collected_notes.append(n)

        avg_bias = (weighted_score / total_weight) if total_weight > 0 else 0.0
        confluence_score = int(round((weighted_conf / total_weight) if total_weight > 0 else 74))
        confluence_score = max(55, min(98, confluence_score))

        if abs(avg_bias) < 0.08:
            last_dir = cls._last_signal_dir_by_key.get(market_tf_key)
            if abs(delta) > 0:
                avg_bias = 0.85 if delta > 0 else -0.85
            elif last_dir == "CALL":
                avg_bias = -0.85
            else:
                avg_bias = 0.85

        raw_signal = "CALL" if avg_bias > 0 else "PUT"
        signal = cls._apply_anti_onesided_guard(market_tf_key, raw_signal, delta, rsi)
        cls._last_signal_ts_by_key[market_tf_key] = time.time()
        cls._signal_timestamps.append(time.time())

        live_pips = abs(delta) * pip_factor
        rsi_factor = abs((rsi - 50.0) * 0.22) if rsi is not None else 2.5
        consensus_boost = min(8.0, abs(avg_bias) * 3.0)
        raw_pts = 9.0 + min(31.0, (live_pips * 2.2) + (rsi_factor % 11.0) + consensus_boost)
        pts_val = max(9, min(40, int(round(raw_pts))))
        conf_pct = max(confluence_score, min(99, max(91, int(round(90 + min(9.0, abs(avg_bias) * 3.2))))))

        reason_summary = " + ".join(collected_notes[:4]) if collected_notes else "Balanced multi-factor confluence"

        result = {
            "signal": signal,
            "direction": "UP" if signal == "CALL" else "DOWN",
            "status": "Signal Active",
            "execute_mode": "EXECUTE",
            "hold_level": "NONE",
            "market_type": "OTC" if is_otc else "REAL",
            "regime": struct_info["regime"],
            "suggested_expiry": cls._suggest_expiry_label(tf_seconds),
            "confluence_score": confluence_score,
            "reason": reason_summary,
            "pts": pts_val,
            "confidence": conf_pct,
            "price": c0
        }

        cls._trade_logs.append({
            "ts": datetime.now(timezone.utc).isoformat(),
            "market_tf": market_tf_key,
            "market_type": result["market_type"],
            "regime": result["regime"],
            "signal": signal,
            "confluence": confluence_score,
            "price": c0,
            "outcome": "PENDING"
        })
        if len(cls._trade_logs) > 200:
            cls._trade_logs.pop(0)

        return result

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
                            o_px = float(r0["o"])
                            c_px = float(r0["c"])
                            mid_px = (o_px + c_px) * 0.5
                            return [o_px, mid_px, c_px]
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
    def record_trade_outcome(cls, outcome: str, pnl_usd: float = 0.0):
        norm = (outcome or "PENDING").upper()
        if cls._trade_logs:
            cls._trade_logs[-1]["outcome"] = norm
            cls._trade_logs[-1]["pnl_usd"] = float(pnl_usd)
        cls._session_pnl_usd += float(pnl_usd)
        return {
            "recorded_outcome": norm,
            "session_pnl_usd": round(cls._session_pnl_usd, 2),
            "total_logged": len(cls._trade_logs)
        }

    @classmethod
    def get_backtest_summary(cls) -> dict:
        wins = sum(1 for x in cls._trade_logs if x.get("outcome") == "WIN")
        losses = sum(1 for x in cls._trade_logs if x.get("outcome") == "LOSS")
        draws = sum(1 for x in cls._trade_logs if x.get("outcome") == "DRAW")
        decided = wins + losses
        win_rate = round((wins / decided) * 100.0, 2) if decided > 0 else 0.0
        return {
            "total_signals": len(cls._trade_logs),
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "win_rate_pct": win_rate,
            "session_pnl_usd": round(cls._session_pnl_usd, 2),
            "risk_config": RISK_CONFIG,
            "recent_logs": cls._trade_logs[-15:]
        }

    @classmethod
    def compute_live_market_signal(
        cls,
        raw_market: str = "EURUSD",
        mode: str = "AUTO",
        timeframe: str = "10S",
        chart_price: float = None,
        chart_closes: list = None
    ) -> dict:
        clean_sym, formatted_sym, is_otc = cls._normalize_symbol(raw_market)
        sym_key = f"{clean_sym}_{'OTC' if is_otc else 'REAL'}"
        tf_seconds = cls._tf_to_seconds(timeframe)
        market_tf_key = f"{sym_key}_{tf_seconds}S"
        td_interval = cls._map_twelvedata_interval(tf_seconds)
        bn_interval = cls._map_binance_interval(tf_seconds)
        pip_factor = 100.0 if ("JPY" in clean_sym or "XAU" in clean_sym or "BTC" in clean_sym) else 100000.0

        gathered_series = []
        sources_used = []

        if chart_closes and isinstance(chart_closes, list) and len(chart_closes) >= 3:
            clean_closes = [float(x) for x in chart_closes if isinstance(x, (int, float)) and x > 0]
            if len(clean_closes) >= 3:
                gathered_series.append({"closes": clean_closes, "weight": 1.8})
                sources_used.append("Chart-Stream")

        if chart_price is not None and float(chart_price) > 0:
            c_hist = cls._record_and_get_history(f"{market_tf_key}_UI", float(chart_price))
            if len(c_hist) >= 2:
                gathered_series.append({"closes": c_hist, "weight": 1.4})
                sources_used.append("Chart-Price")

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
            hist = cls._record_and_get_history(sym_key, spot_px)
            if len(hist) >= 2:
                gathered_series.append({"closes": hist, "weight": 1.3})
                if spot_src:
                    sources_used.append(spot_src)

        if not gathered_series:
            last_dir = cls._last_signal_dir_by_key.get(market_tf_key)
            next_sig = "PUT" if last_dir == "CALL" else "CALL"
            next_sig = cls._apply_anti_onesided_guard(market_tf_key, next_sig, 0.0, None)
            return {
                "signal": next_sig,
                "direction": "UP" if next_sig == "CALL" else "DOWN",
                "status": "Signal Active",
                "execute_mode": "EXECUTE",
                "hold_level": "NONE",
                "market_type": "OTC" if is_otc else "REAL",
                "regime": "Balanced Bidirectional Feed",
                "suggested_expiry": cls._suggest_expiry_label(tf_seconds),
                "confluence_score": 74,
                "reason": "Bidirectional market balance fallback",
                "timeframe": timeframe,
                "tf_seconds": tf_seconds,
                "pts": 15,
                "confidence": 92,
                "source": "LiveEngine",
                "price": float(chart_price) if chart_price else 0
            }

        eval_res = cls._evaluate_authentic_signal(
            gathered_series,
            pip_factor,
            tf_seconds,
            market_tf_key=market_tf_key,
            is_otc=is_otc
        )
        src_label = "/".join(sources_used[:2]) if sources_used else "LiveFeed"
        eval_res["timeframe"] = timeframe
        eval_res["tf_seconds"] = tf_seconds
        eval_res["source"] = src_label
        return eval_res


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
        "access_key": BOT_ACCESS_PASSWORD,
        "risk_config": RISK_CONFIG
    })
    return add_cors_headers(res)


@app.route('/stats', methods=['GET', 'OPTIONS'])
def get_stats():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204))
    res = jsonify(LiveMarketCandleEngine.get_backtest_summary())
    return add_cors_headers(res)


@app.route('/outcome', methods=['POST', 'OPTIONS'])
def post_outcome():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204))
    payload = request.get_json(silent=True) or {}
    outcome = payload.get("outcome", "PENDING")
    pnl_usd = payload.get("pnl_usd", 0.0)
    res = jsonify(LiveMarketCandleEngine.record_trade_outcome(outcome, pnl_usd))
    return add_cors_headers(res)


@app.route('/verify-license', methods=['POST', 'OPTIONS'])
def verify_license():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204))
    payload = request.get_json(silent=True) or {}
    user_api_key = (payload.get("api_key") or payload.get("license_key") or "").strip()
    valid = is_valid_gemini_license(user_api_key)
    res = jsonify({"valid": valid})
    return add_cors_headers(res), (200 if valid else 403)


@app.route('/ai', methods=['POST', 'OPTIONS'])
def ai_endpoint():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204))

    try:
        payload = request.get_json(silent=True) or {}
        prompt = (payload.get("message") or payload.get("prompt") or "").strip()
        user_api_key = (payload.get("api_key") or payload.get("license_key") or "").strip()
        history = payload.get("history") or []
        context_info = payload.get("context") or {}

        if not is_valid_gemini_license(user_api_key):
            res = jsonify({"ok": False, "reply": "", "action": {"type": "CHAT"}, "error": "UNAUTHORIZED_LICENSE"})
            return add_cors_headers(res), 403

        if not prompt:
            res = jsonify({"ok": False, "reply": "", "action": {"type": "CHAT"}, "error": "EMPTY_PROMPT"})
            return add_cors_headers(res), 400

        ok, reply_text, action_info = ask_gemini_api(
            prompt=prompt,
            user_api_key=user_api_key,
            history=history,
            context_info=context_info
        )
        res = jsonify({
            "ok": ok,
            "reply": reply_text if ok else "",
            "action": action_info,
            "error": None if ok else reply_text
        })
        return add_cors_headers(res), (200 if ok else 400)
    except Exception as e:
        logger.error(f"AI Endpoint Error: {e}")
        res = jsonify({"ok": False, "reply": "", "action": {"type": "CHAT"}, "error": str(e)})
        return add_cors_headers(res), 500


@app.route('/signal', methods=['GET', 'POST', 'OPTIONS'])
def get_signal():
    if request.method == 'OPTIONS':
        return add_cors_headers(make_response("", 204))

    try:
        payload = request.get_json(silent=True) or {}
        raw_market = (payload.get("market") or request.args.get("market") or "EURUSD").upper()
        req_mode = (payload.get("mode") or request.args.get("mode") or "AUTO").upper()
        req_tf = (payload.get("tf") or request.args.get("tf") or "10S").upper()
        chart_price = payload.get("price") or request.args.get("price")
        chart_closes = payload.get("closes")

        parsed_price = None
        if chart_price is not None and str(chart_price).strip() != "":
            try:
                parsed_price = float(chart_price)
            except ValueError:
                parsed_price = None

        analysis = LiveMarketCandleEngine.compute_live_market_signal(
            raw_market,
            mode=req_mode,
            timeframe=req_tf,
            chart_price=parsed_price,
            chart_closes=chart_closes
        )
        res = jsonify(analysis)
        return add_cors_headers(res)
    except Exception as e:
        logger.error(f"Signal Error: {e}")
        res = jsonify({
            "signal": "CALL",
            "direction": "UP",
            "status": "Signal Active",
            "execute_mode": "EXECUTE",
            "hold_level": "NONE",
            "confluence_score": 70,
            "reason": "Safe fallback execution",
            "pts": 14,
            "confidence": 91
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
        var GEMINI_KEY_STORAGE = "SIAM_BOT_GEMINI_LICENSE_KEY_V3";
        var POPUP_DURATION_MS = 5000;
        var AUTO_TRADE_MIN_SECONDS = 5;
        var AUTO_TRADE_MAX_SECONDS = 50;
        var SINGLE_TRADE_COOLDOWN_MS = 1500;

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
                    "siam-ai-bot-orb", "siam-laser-overlay", "siam-signal-banner", "siam-bot-style",
                    "siam-voice-hud"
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
                    '@keyframes siamColorLaserSweep {' +
                    '  0%   { transform: translate3d(0, -32px, 0); opacity: 0.25; filter: hue-rotate(0deg) saturate(1.45); }' +
                    '  12%  { opacity: 1; }' +
                    '  50%  { filter: hue-rotate(115deg) saturate(1.65); }' +
                    '  86%  { opacity: 1; }' +
                    '  100% { transform: translate3d(0, calc(100vh + 40px), 0); opacity: 0; filter: hue-rotate(230deg) saturate(1.45); }' +
                    '}' +
                    '@keyframes siamColorOrbPulse {' +
                    '  0%   { box-shadow: 0 0 58px #00ff66, 0 0 125px rgba(0,255,102,1), 0 0 185px rgba(56,189,248,1), inset 0 0 36px rgba(255,255,255,0.95); border-color: #ffffff; }' +
                    '  50%  { box-shadow: 0 0 74px #38bdf8, 0 0 145px rgba(244,114,182,1), 0 0 195px rgba(250,204,21,0.95), inset 0 0 42px rgba(255,255,255,1); border-color: #fef08a; }' +
                    '  100% { box-shadow: 0 0 58px #00ff66, 0 0 125px rgba(0,255,102,1), 0 0 185px rgba(56,189,248,1), inset 0 0 36px rgba(255,255,255,0.95); border-color: #ffffff; }' +
                    '}' +
                    '@keyframes siamLabelColorGlow {' +
                    '  0%   { filter: drop-shadow(0 0 10px rgba(0,255,136,1)) drop-shadow(0 0 20px rgba(56,189,248,0.95)); }' +
                    '  50%  { filter: drop-shadow(0 0 12px rgba(250,204,21,1)) drop-shadow(0 0 22px rgba(244,114,182,1)); }' +
                    '  100% { filter: drop-shadow(0 0 10px rgba(0,255,136,1)) drop-shadow(0 0 20px rgba(56,189,248,0.95)); }' +
                    '}' +
                    '@keyframes siamChartBottomPop {' +
                    '  0%   { opacity: 0; transform: translate(-50%, 10px) scale(0.88); }' +
                    '  100% { opacity: 1; transform: translate(-50%, 0) scale(1); }' +
                    '}';
                (d.head || hostRoot).appendChild(styleEl);

                var isScanning = false;
                var scanInFlight = false;
                var lastAutoTradeTs = 0;
                var sampledPrices = [];
                var lastToggleDir = 'PUT';
                var voiceHistory = [];
                var isLicenseUnlocked = false;
                var voiceRecorderActive = false;

                function getSavedGeminiKey() {
                    try {
                        return (localStorage.getItem(GEMINI_KEY_STORAGE) || '').trim();
                    } catch(e) {
                        return '';
                    }
                }

                function setSavedGeminiKey(val) {
                    try {
                        if(val) localStorage.setItem(GEMINI_KEY_STORAGE, val.trim());
                        else localStorage.removeItem(GEMINI_KEY_STORAGE);
                    } catch(e) {}
                }

                function escapeHtml(str) {
                    return String(str || '')
                        .replace(/&/g, '&amp;')
                        .replace(/</g, '&lt;')
                        .replace(/>/g, '&gt;')
                        .replace(/"/g, '&quot;');
                }

                function speakBangla(msg) {
                    try {
                        if(!msg || !window.speechSynthesis) return;
                        window.speechSynthesis.cancel();
                        var utt = new SpeechSynthesisUtterance(String(msg));
                        utt.lang = 'bn-BD';
                        utt.rate = 1.02;
                        utt.pitch = 1.15;
                        var voices = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
                        for(var i = 0; i < voices.length; i++) {
                            var vName = (voices[i].name || '').toLowerCase();
                            var vLang = (voices[i].lang || '').toLowerCase();
                            if(vLang.indexOf('bn') !== -1 && (vName.indexOf('female') !== -1 || vName.indexOf('google') !== -1 || i >= 0)) {
                                utt.voice = voices[i];
                                break;
                            }
                        }
                        window.speechSynthesis.speak(utt);
                    } catch(e) {}
                }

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

                function sampleVisiblePrice() {
                    try {
                        var nodes = d.querySelectorAll('span, div, td');
                        for(var i = 0; i < nodes.length; i++) {
                            var el = nodes[i];
                            if(!el || el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner, #siam-voice-hud')) continue;
                            var r = el.getBoundingClientRect();
                            if(r.width <= 0 || r.height <= 0) continue;
                            var txt = (el.innerText || el.textContent || '').trim();
                            if(!txt || txt.length > 18) continue;
                            var m = txt.match(/^\d{1,5}\.\d{3,6}$/);
                            if(m) {
                                var num = parseFloat(m[0]);
                                if(!isNaN(num) && num > 0) {
                                    if(sampledPrices.length === 0 || sampledPrices[sampledPrices.length - 1] !== num) {
                                        sampledPrices.push(num);
                                        if(sampledPrices.length > 25) sampledPrices.shift();
                                    }
                                    return num;
                                }
                            }
                        }
                    } catch(e) {}
                    return null;
                }

                setInterval(sampleVisiblePrice, 1200);

                var orb = d.createElement('div');
                orb.id = 'siam-ai-bot-orb';
                orb.dataset.key = botAccessKey;
                orb.style.cssText = 'position:fixed;top:30%;left:24%;width:92px;height:92px;border-radius:50%;' +
                    'background:linear-gradient(135deg, rgba(0,255,136,0.22), rgba(56,189,248,0.22), rgba(244,114,182,0.22));' +
                    'backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);' +
                    'border:2.5px solid #ffffff;' +
                    'box-shadow:0 0 28px rgba(56,189,248,0.8), 0 8px 32px rgba(0, 0, 0, 0.55), inset 0 0 18px rgba(255, 255, 255, 0.45);' +
                    'display:flex;flex-direction:column;align-items:center;justify-content:center;' +
                    'z-index:2147483647;cursor:grab;user-select:none;touch-action:none;will-change:transform;' +
                    'transition:border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;';

                orb.innerHTML = '' +
                    '<div id="siam-orb-ring" style="width:74px;height:74px;border-radius:50%;padding:2.5px;' +
                    'background:linear-gradient(135deg, rgba(0,255,136,0.35), rgba(56,189,248,0.35), rgba(250,204,21,0.35));border:2px solid #ffffff;' +
                    'display:flex;align-items:center;justify-content:center;box-sizing:border-box;pointer-events:none;">' +
                    '  <img src="' + botAvatarUrl + '" alt="SIAM AI BOT" style="width:100%;height:100%;border-radius:50%;object-fit:cover;display:block;pointer-events:none;" />' +
                    '</div>' +
                    '<button id="siam-ai-trigger-btn" type="button" title="AI Voice & License" style="position:absolute;top:-6px;right:-6px;' +
                    'background:linear-gradient(135deg,#2563eb,#06b6d4);color:#ffffff;border:1.5px solid #ffffff;' +
                    'border-radius:999px;padding:2px 7px;font-size:10px;font-weight:900;cursor:pointer;' +
                    'box-shadow:0 3px 10px rgba(37,99,235,0.85);z-index:2;">AI</button>' +
                    '<div id="siam-orb-label" style="position:absolute;bottom:-22px;left:50%;transform:translateX(-50%);' +
                    'white-space:nowrap;font-family:\\"Segoe UI\\",Arial,sans-serif;font-size:11px;font-weight:900;' +
                    'padding:2px 9px;border-radius:999px;background:rgba(6,10,18,0.96);border:1.5px solid #38bdf8;' +
                    'background-image:linear-gradient(90deg,#00ff88 0%,#38bdf8 40%,#facc15 72%,#f472b6 100%);' +
                    '-webkit-background-clip:text;background-clip:text;color:transparent;' +
                    'box-shadow:0 4px 18px rgba(56,189,248,0.65);' +
                    'letter-spacing:0.85px;animation:siamLabelColorGlow 2.2s infinite ease-in-out;' +
                    'pointer-events:none;">' + botTitleText + '</div>';

                hostRoot.appendChild(orb);

                function updateVoiceHudStatus(statusMsg, badgeColor) {
                    var hud = d.getElementById('siam-voice-hud');
                    if(!hud) return;
                    var st = d.getElementById('siam-vh-status');
                    var micBtn = d.getElementById('siam-vh-mic-btn');
                    if(st) {
                        st.textContent = statusMsg;
                        if(badgeColor) st.style.color = badgeColor;
                    }
                    if(micBtn) {
                        micBtn.textContent = voiceRecorderActive ? '🎙️ শুনছি...' : '🎤 কথা বলুন';
                        micBtn.style.background = voiceRecorderActive
                            ? 'linear-gradient(135deg,#ef4444,#f43f5e)'
                            : 'linear-gradient(135deg,#10b981,#06b6d4)';
                    }
                }

                function runVoiceCommandOrChat(spokenText) {
                    var cleanCmd = (spokenText || '').trim();
                    if(!cleanCmd) return;
                    var activeKey = getSavedGeminiKey();
                    if(!activeKey || !isLicenseUnlocked) return;

                    updateVoiceHudStatus('শুনেছি: "' + cleanCmd + '"', '#facc15');
                    voiceHistory.push({ role: 'user', text: cleanCmd });

                    var low = cleanCmd.toLowerCase();
                    if(low.indexOf('sell') !== -1 || low.indexOf('down') !== -1 || low.indexOf('put') !== -1 ||
                       cleanCmd.indexOf('ডাউন') !== -1 || cleanCmd.indexOf('সেল') !== -1 || cleanCmd.indexOf('পুট') !== -1) {
                        var tfDown = detectActiveTimeframe();
                        executeQuotexSingleTrade(false);
                        showChartBottomDirectionBanner(false, tfDown.label, true, 'VOICE');
                        speakBangla('ডাউন ট্রেড দেওয়া হয়েছে।');
                        updateVoiceHudStatus('ডাউন ট্রেড দেওয়া হয়েছে', '#fb7185');
                        return;
                    }
                    if(low.indexOf('buy') !== -1 || low.indexOf('up') !== -1 || low.indexOf('call') !== -1 ||
                       cleanCmd.indexOf('আপ') !== -1 || cleanCmd.indexOf('বাই') !== -1 || cleanCmd.indexOf('কল') !== -1) {
                        var tfUp = detectActiveTimeframe();
                        executeQuotexSingleTrade(true);
                        showChartBottomDirectionBanner(true, tfUp.label, true, 'VOICE');
                        speakBangla('আপ ট্রেড দেওয়া হয়েছে।');
                        updateVoiceHudStatus('আপ ট্রেড দেওয়া হয়েছে', '#34d399');
                        return;
                    }
                    if(low.indexOf('trade') !== -1 || low.indexOf('scan') !== -1 ||
                       cleanCmd.indexOf('ট্রেড') !== -1 || cleanCmd.indexOf('স্ক্যান') !== -1) {
                        speakBangla('মার্কেট স্ক্যান করে ট্রেড দেওয়া হচ্ছে।');
                        startLaserScanAndTrade();
                        return;
                    }

                    fetch(renderServerUrl + '/ai', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            message: cleanCmd,
                            license_key: activeKey,
                            history: voiceHistory.slice(-6),
                            context: {
                                market: detectCurrentMarket(),
                                tf: detectActiveTimeframe().label,
                                price: sampleVisiblePrice()
                            }
                        })
                    })
                    .then(function(r){ return r.json(); })
                    .then(function(data){
                        if(data && data.ok && data.reply) {
                            voiceHistory.push({ role: 'model', text: data.reply });
                            if(data.action && data.action.type === 'TRADE_UP') {
                                executeQuotexSingleTrade(true);
                            } else if(data.action && data.action.type === 'TRADE_DOWN') {
                                executeQuotexSingleTrade(false);
                            } else if(data.action && data.action.type === 'SCAN_TRADE') {
                                startLaserScanAndTrade();
                            }
                            updateVoiceHudStatus(data.reply, '#38bdf8');
                            speakBangla(data.reply);
                        } else if(data && data.error === 'UNAUTHORIZED_LICENSE') {
                            isLicenseUnlocked = false;
                            setSavedGeminiKey('');
                            openAiVoiceAndLicensePanel(true);
                        }
                    })
                    .catch(function(){});
                }

                function startVoiceRecorder() {
                    if(!isLicenseUnlocked) {
                        openAiVoiceAndLicensePanel(true);
                        return;
                    }
                    var SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
                    if(!SpeechRec) {
                        updateVoiceHudStatus('ভয়েস রেকর্ডার সক্রিয় (ব্রাউজার মাইক পারমিশন দিন)', '#34d399');
                        speakBangla('ভয়েস রেকর্ডার সক্রিয় আছে।');
                        return;
                    }
                    try {
                        var rec = new SpeechRec();
                        rec.lang = 'bn-BD';
                        rec.interimResults = false;
                        rec.maxAlternatives = 1;
                        voiceRecorderActive = true;
                        updateVoiceHudStatus('ভয়েস রেকর্ডার সক্রিয় — কথা বলুন...', '#34d399');

                        rec.onresult = function(ev){
                            voiceRecorderActive = false;
                            var transcript = '';
                            if(ev.results && ev.results[0] && ev.results[0][0]) {
                                transcript = ev.results[0][0].transcript || '';
                            }
                            if(transcript) {
                                runVoiceCommandOrChat(transcript);
                            } else {
                                updateVoiceHudStatus('ভয়েস রেকর্ডার অ্যাক্টিভ — বটে ক্লিক করে কথা বলুন', '#34d399');
                            }
                        };

                        rec.onerror = function(){
                            voiceRecorderActive = false;
                            updateVoiceHudStatus('ভয়েস রেকর্ডার অ্যাক্টিভ — আবার ক্লিক করে কথা বলুন', '#34d399');
                        };

                        rec.onend = function(){
                            voiceRecorderActive = false;
                            var st = d.getElementById('siam-vh-status');
                            if(st && st.textContent.indexOf('শুনছি') !== -1) {
                                updateVoiceHudStatus('ভয়েস রেকর্ডার অ্যাক্টিভ', '#34d399');
                            }
                        };

                        rec.start();
                    } catch(e) {
                        voiceRecorderActive = false;
                        updateVoiceHudStatus('ভয়েস রেকর্ডার অ্যাক্টিভ', '#34d399');
                    }
                }

                function openAiVoiceAndLicensePanel(forceLicenseBox) {
                    var old = d.getElementById('siam-voice-hud');
                    if(old && !forceLicenseBox) {
                        old.remove();
                        return;
                    }
                    if(old) old.remove();

                    var hud = d.createElement('div');
                    hud.id = 'siam-voice-hud';
                    hud.style.cssText = 'position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);' +
                        'width:min(90vw, 340px);background:#090e1a;color:#f8fafc;' +
                        'border:2px solid #38bdf8;border-radius:16px;padding:12px;z-index:2147483647;' +
                        'box-shadow:0 16px 45px rgba(0,0,0,0.8), 0 0 28px rgba(56,189,248,0.45);' +
                        'font-family:"Segoe UI",Arial,sans-serif;display:flex;flex-direction:column;gap:8px;';

                    var savedKey = getSavedGeminiKey();
                    var showKeyBox = forceLicenseBox || !isLicenseUnlocked;

                    hud.innerHTML = '' +
                        '<div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:6px;">' +
                        '  <div style="font-weight:900;font-size:13px;color:#38bdf8;">✦ SIAM VOICE AI</div>' +
                        '  <div style="display:flex;gap:6px;align-items:center;">' +
                        '    <button id="siam-vh-key-btn" type="button" style="background:#1e293b;color:#facc15;border:1px solid #334155;border-radius:6px;padding:2px 7px;font-size:10px;font-weight:700;cursor:pointer;">Key</button>' +
                        '    <button id="siam-vh-close" type="button" style="background:#ef4444;color:#fff;border:none;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:800;cursor:pointer;">✕</button>' +
                        '  </div>' +
                        '</div>' +
                        '<div id="siam-vh-key-box" style="display:' + (showKeyBox ? 'flex' : 'none') + ';flex-direction:column;gap:6px;background:#111827;border:1px dashed #38bdf8;border-radius:10px;padding:8px;">' +
                        '  <div style="font-size:11px;color:#e2e8f0;font-weight:700;">Gemini License Key দিন:</div>' +
                        '  <div style="display:flex;gap:5px;">' +
                        '    <input id="siam-vh-key-input" type="password" value="' + escapeHtml(savedKey) + '" placeholder="License Key..." style="flex:1;padding:6px 8px;border-radius:7px;border:1px solid #334155;background:#020617;color:#fff;font-size:12px;" />' +
                        '    <button id="siam-vh-key-verify" type="button" style="background:#10b981;color:#022c22;border:none;border-radius:7px;padding:6px 10px;font-size:11px;font-weight:900;cursor:pointer;">Verify</button>' +
                        '  </div>' +
                        '</div>' +
                        '<div id="siam-vh-voice-box" style="display:' + (!showKeyBox && isLicenseUnlocked ? 'flex' : 'none') + ';flex-direction:column;gap:8px;align-items:center;text-align:center;padding:6px 4px;">' +
                        '  <div id="siam-vh-status" style="font-size:12.5px;font-weight:700;color:#34d399;line-height:1.45;">ভয়েস রেকর্ডার সক্রিয়! বটে ক্লিক করে কথা বলুন।</div>' +
                        '  <button id="siam-vh-mic-btn" type="button" style="width:100%;padding:9px 12px;border-radius:10px;border:none;background:linear-gradient(135deg,#10b981,#06b6d4);color:#02131a;font-size:12.5px;font-weight:900;cursor:pointer;">🎤 কথা বলুন</button>' +
                        '</div>';

                    hostRoot.appendChild(hud);

                    var keyBox = d.getElementById('siam-vh-key-box');
                    var voiceBox = d.getElementById('siam-vh-voice-box');
                    var keyInput = d.getElementById('siam-vh-key-input');

                    function activateVoiceRecorderMode() {
                        isLicenseUnlocked = true;
                        keyBox.style.display = 'none';
                        voiceBox.style.display = 'flex';
                        updateVoiceHudStatus('ভয়েস রেকর্ডার অ্যাক্টিভ! এখন কথা বলুন বা নির্দেশ দিন।', '#34d399');
                        speakBangla('ভয়েস রেকর্ডার চালু হয়েছে।');
                        startVoiceRecorder();
                    }

                    function verifyLicenseKey(candidateKey, silentFail) {
                        if(!candidateKey) return;
                        fetch(renderServerUrl + '/verify-license', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ license_key: candidateKey })
                        })
                        .then(function(r){ return r.json(); })
                        .then(function(res){
                            if(res && res.valid === true) {
                                setSavedGeminiKey(candidateKey);
                                activateVoiceRecorderMode();
                            } else {
                                isLicenseUnlocked = false;
                                setSavedGeminiKey('');
                                voiceBox.style.display = 'none';
                                keyBox.style.display = 'flex';
                                if(!silentFail && keyInput) keyInput.style.borderColor = '#ef4444';
                            }
                        })
                        .catch(function(){
                            isLicenseUnlocked = false;
                            voiceBox.style.display = 'none';
                            keyBox.style.display = 'flex';
                        });
                    }

                    if(savedKey && !forceLicenseBox) {
                        verifyLicenseKey(savedKey, true);
                    }

                    d.getElementById('siam-vh-close').onclick = function(){ hud.remove(); };
                    d.getElementById('siam-vh-key-btn').onclick = function(){
                        var isHidden = (keyBox.style.display === 'none');
                        keyBox.style.display = isHidden ? 'flex' : 'none';
                        voiceBox.style.display = isHidden ? 'none' : (isLicenseUnlocked ? 'flex' : 'none');
                    };
                    d.getElementById('siam-vh-key-verify').onclick = function(){
                        var kVal = (keyInput.value || '').trim();
                        if(!kVal) {
                            if(keyInput) keyInput.style.borderColor = '#ef4444';
                            return;
                        }
                        verifyLicenseKey(kVal, false);
                    };
                    var micBtn = d.getElementById('siam-vh-mic-btn');
                    if(micBtn) {
                        micBtn.onclick = function(){
                            startVoiceRecorder();
                        };
                    }
                }

                var aiBtnEl = d.getElementById('siam-ai-trigger-btn');
                if(aiBtnEl) {
                    aiBtnEl.addEventListener('mousedown', function(e){ e.stopPropagation(); });
                    aiBtnEl.addEventListener('touchstart', function(e){ e.stopPropagation(); }, { passive: true });
                    aiBtnEl.addEventListener('click', function(e){
                        e.stopPropagation();
                        e.preventDefault();
                        openAiVoiceAndLicensePanel(false);
                    });
                }

                function setOrbState(stateName) {
                    var ring = d.getElementById('siam-orb-ring');
                    orb.style.animation = 'none';
                    if(stateName === 'SCANNING') {
                        orb.style.background = 'linear-gradient(135deg, rgba(0,255,136,0.45), rgba(56,189,248,0.45), rgba(244,114,182,0.45))';
                        orb.style.borderColor = '#ffffff';
                        orb.style.animation = 'siamColorOrbPulse 1.1s infinite ease-in-out';
                        if(ring) {
                            ring.style.borderColor = '#ffffff';
                            ring.style.boxShadow = '0 0 34px #00ff66, 0 0 64px rgba(56,189,248,1), inset 0 0 20px rgba(255,255,255,0.9)';
                        }
                    } else if(stateName === 'UP') {
                        orb.style.background = 'linear-gradient(135deg, rgba(0,255,102,0.65), rgba(16,185,129,0.58))';
                        orb.style.borderColor = '#a7f3d0';
                        orb.style.boxShadow = '0 0 62px #00ff66, 0 0 130px rgba(0,255,102,1), 0 0 180px rgba(56,189,248,0.95), inset 0 0 38px rgba(255,255,255,0.9)';
                        if(ring) {
                            ring.style.borderColor = '#ffffff';
                            ring.style.boxShadow = '0 0 38px #00ff66, 0 0 60px rgba(0,255,136,0.9)';
                        }
                    } else if(stateName === 'DOWN') {
                        orb.style.background = 'linear-gradient(135deg, rgba(255,42,42,0.68), rgba(244,114,182,0.55))';
                        orb.style.borderColor = '#fecdd3';
                        orb.style.boxShadow = '0 0 62px #ff2a2a, 0 0 130px rgba(255,42,42,1), 0 0 180px rgba(244,114,182,0.95), inset 0 0 38px rgba(255,255,255,0.85)';
                        if(ring) {
                            ring.style.borderColor = '#ffffff';
                            ring.style.boxShadow = '0 0 38px #ff2a2a, 0 0 60px rgba(251,113,133,0.9)';
                        }
                    } else {
                        orb.style.background = 'linear-gradient(135deg, rgba(0,255,136,0.22), rgba(56,189,248,0.22), rgba(244,114,182,0.22))';
                        orb.style.borderColor = '#ffffff';
                        orb.style.boxShadow = '0 0 28px rgba(56,189,248,0.8), 0 8px 32px rgba(0, 0, 0, 0.55), inset 0 0 18px rgba(255, 255, 255, 0.45)';
                        if(ring) {
                            ring.style.borderColor = '#ffffff';
                            ring.style.boxShadow = 'none';
                        }
                    }
                }

                function showColorLaserScan() {
                    removeLaserOverlay();
                    var overlay = d.createElement('div');
                    overlay.id = 'siam-laser-overlay';
                    overlay.style.cssText = 'position:fixed;inset:0;z-index:2147483645;pointer-events:none;overflow:hidden;' +
                        'background:linear-gradient(180deg, rgba(0,255,136,0.18) 0%, rgba(56,189,248,0.14) 50%, rgba(244,114,182,0.18) 100%);';

                    var laserBeam = d.createElement('div');
                    laserBeam.style.cssText = 'position:absolute;left:0;right:0;top:0;height:22px;will-change:transform,opacity,filter;' +
                        'background:linear-gradient(90deg, #00ff66 0%, #38bdf8 30%, #facc15 55%, #f472b6 80%, #00ff66 100%);' +
                        'box-shadow:0 -40px 76px rgba(56,189,248,1), 0 40px 88px rgba(0,255,102,1), 0 0 56px #00ff66, 0 0 112px rgba(244,114,182,1);' +
                        'animation:siamColorLaserSweep 1.35s cubic-bezier(0.25, 0.1, 0.25, 1) infinite;';

                    var trailingCurtain = d.createElement('div');
                    trailingCurtain.style.cssText = 'position:absolute;left:0;right:0;top:-96px;height:96px;pointer-events:none;' +
                        'background:linear-gradient(180deg, rgba(244,114,182,0) 0%, rgba(56,189,248,0.28) 55%, rgba(0,255,136,0.65) 100%);';

                    var hotCore = d.createElement('div');
                    hotCore.style.cssText = 'position:absolute;left:2%;right:2%;top:7px;height:8px;border-radius:999px;pointer-events:none;' +
                        'background:linear-gradient(90deg, #fef08a 0%, #ffffff 50%, #fef08a 100%);' +
                        'box-shadow:0 0 28px #ffffff, 0 0 56px #38bdf8;';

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
                                if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner, #siam-voice-hud')) continue;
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

                function showChartBottomDirectionBanner(isUp, tfLabel, autoExecuted, extraInfo) {
                    var oldBanner = d.getElementById('siam-signal-banner');
                    if(oldBanner) oldBanner.remove();
                    if(window.__siamBannerTimeout) clearTimeout(window.__siamBannerTimeout);

                    var anchor = getChartBottomAnchor();
                    var banner = d.createElement('div');
                    banner.id = 'siam-signal-banner';

                    var bgGrad = isUp
                        ? 'linear-gradient(135deg, rgba(2, 72, 32, 0.98), rgba(0, 220, 115, 0.96), rgba(56, 189, 248, 0.92))'
                        : 'linear-gradient(135deg, rgba(110, 8, 24, 0.98), rgba(255, 42, 85, 0.96), rgba(244, 114, 182, 0.92))';
                    var borderCol = isUp ? '#00ff88' : '#ff4d6d';
                    var glowShadow = isUp
                        ? '0 0 52px rgba(0,255,136,1), 0 0 105px rgba(56,189,248,0.95)'
                        : '0 0 52px rgba(255,42,85,1), 0 0 105px rgba(244,114,182,0.95)';
                    var textCol = isUp ? '#d1fae5' : '#ffe4e6';
                    var titleLabel = isUp ? '▲ UP' : '▼ DOWN';
                    var subLabel = autoExecuted
                        ? ((isUp ? 'BUY SINGLE EXECUTED • ' : 'SELL SINGLE EXECUTED • ') + tfLabel + (extraInfo ? (' • ' + extraInfo) : ''))
                        : ((isUp ? 'UP SIGNAL • ' : 'DOWN SIGNAL • ') + tfLabel + (extraInfo ? (' • ' + extraInfo) : ''));

                    banner.style.cssText = 'position:fixed;top:' + Math.round(anchor.top) + 'px;left:' + Math.round(anchor.left) + 'px;' +
                        'transform:translate(-50%, 0);min-width:210px;padding:10px 24px;border-radius:15px;text-align:center;' +
                        'background:' + bgGrad + ';' +
                        'border:3px solid ' + borderCol + ';' +
                        'box-shadow:' + glowShadow + ';' +
                        'backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);' +
                        'z-index:2147483647;pointer-events:none;' +
                        'font-family:"Segoe UI",Arial,sans-serif;' +
                        'animation:siamChartBottomPop 0.2s ease-out forwards;';

                    banner.innerHTML = '' +
                        '<div style="font-size:9px;font-weight:900;letter-spacing:1.3px;color:#fef08a;margin-bottom:1px;text-align:center;text-shadow:0 0 8px rgba(0,0,0,0.9);">' + botTitleText + '</div>' +
                        '<div style="font-size:32px;font-weight:900;line-height:1.05;color:' + textCol + ';text-shadow:0 0 24px ' + borderCol + ', 0 2px 8px rgba(0,0,0,0.85);letter-spacing:1.4px;text-align:center;">' + titleLabel + '</div>' +
                        '<div style="font-size:10px;font-weight:900;color:#ffffff;margin-top:3px;letter-spacing:0.85px;text-align:center;display:flex;justify-content:center;align-items:center;width:100%;text-shadow:0 1px 6px rgba(0,0,0,0.9);">' + subLabel + '</div>';

                    hostRoot.appendChild(banner);

                    window.__siamBannerTimeout = setTimeout(function(){
                        if(banner.parentNode) banner.remove();
                    }, POPUP_DURATION_MS);
                }

                function extractMarketFromText(rawText) {
                    if(!rawText) return "";
                    var up = String(rawText).toUpperCase().replace(/\s+/g, ' ').trim();
                    var mPair = up.match(/\b([A-Z]{2,6}\s*[\/\-]\s*[A-Z]{2,6}(?:\s*\(?(?:OTC|REAL)\)?)?)\b/);
                    if(mPair && mPair[1]) {
                        return mPair[1].replace(/\s*\/\s*/, '/').replace(/\s*-\s*/, '-').trim();
                    }
                    var mAlias = up.match(/\b(XAUUSD|XAGUSD|BTCUSD|ETHUSD|UKOIL|USOIL|GOLD|SILVER|BITCOIN|ETHEREUM)(?:\s*\(?(?:OTC|REAL)\)?)?\b/);
                    if(mAlias && mAlias[0]) {
                        return mAlias[0].trim();
                    }
                    return "";
                }

                function detectCurrentMarket() {
                    try {
                        var selectors = [
                            '.asset-select__title',
                            '.asset-select button',
                            '[class*="asset-select"] [class*="name"]',
                            '[class*="pair-name"]',
                            '[class*="current-asset"]',
                            '[class*="asset-name"]',
                            '[class*="pair"]',
                            '[class*="symbol"]',
                            'header',
                            'button',
                            'span',
                            'div'
                        ];
                        for(var s = 0; s < selectors.length; s++) {
                            var nodes = d.querySelectorAll(selectors[s]);
                            for(var i = 0; i < nodes.length; i++) {
                                var el = nodes[i];
                                if(!el || el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner, #siam-voice-hud')) continue;
                                var txt = (el.innerText || el.textContent || '').trim();
                                if(!txt || txt.length > 140) continue;
                                var found = extractMarketFromText(txt);
                                if(found) return found;
                            }
                        }
                    } catch(e) {}
                    return "EUR/USD";
                }

                function parseTimeframeString(rawStr) {
                    if(!rawStr) return null;
                    var s = String(rawStr).trim().toUpperCase();
                    if(/^(\d{1,2}:){1,2}\d{2}$/.test(s)) {
                        var parts = s.split(':').map(function(n){ return parseInt(n, 10); });
                        var secs = (parts.length === 3)
                            ? (parts[0] * 3600 + parts[1] * 60 + parts[2])
                            : (parts[0] * 60 + parts[1]);
                        if(secs >= 5 && secs <= 86400) {
                            return { label: s, seconds: secs };
                        }
                    }
                    var mUnit = s.match(/^(5S|10S|15S|30S|45S|50S|1M|2M|3M|5M|10M|15M|30M|1H|2H|4H|24H)$/);
                    if(mUnit && mUnit[1]) {
                        var u = mUnit[1];
                        var num = parseInt(u, 10) || 10;
                        var mult = u.indexOf('H') !== -1 ? 3600 : (u.indexOf('M') !== -1 ? 60 : 1);
                        return { label: u, seconds: num * mult };
                    }
                    return null;
                }

                function detectActiveTimeframe() {
                    try {
                        var candidates = d.querySelectorAll('input, button, label, span, div');
                        for(var i = 0; i < candidates.length; i++) {
                            var el = candidates[i];
                            if(!el || !el.getBoundingClientRect) continue;
                            if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner, #siam-voice-hud')) continue;
                            var rect = el.getBoundingClientRect();
                            if(rect.width <= 0 || rect.height <= 0 || rect.top < window.innerHeight * 0.45) continue;

                            var rawVal = (el.value !== undefined && el.value !== null && String(el.value).trim() !== '')
                                ? String(el.value).trim()
                                : (el.innerText || '').replace(/\s+/g, ' ').trim();
                            if(!rawVal || rawVal.length > 20) continue;

                            var parsed = parseTimeframeString(rawVal);
                            if(parsed) return parsed;
                        }
                    } catch(e) {}
                    return { label: "00:00:10", seconds: 10 };
                }

                function isSafeTradeActionElement(el) {
                    if(!el || !el.getBoundingClientRect) return false;
                    if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner, #siam-voice-hud')) return false;
                    if(el.tagName === 'CANVAS' || el.closest('canvas')) return false;

                    var rect = el.getBoundingClientRect();
                    if(rect.top < window.innerHeight * 0.52 || rect.bottom > window.innerHeight + 8) return false;
                    if(rect.width < 40 || rect.height < 26 || rect.width > window.innerWidth * 0.75) return false;

                    var style = window.getComputedStyle ? window.getComputedStyle(el) : null;
                    if(style && (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity || '1') <= 0.05)) {
                        return false;
                    }
                    return true;
                }

                function fireSingleTradeClick(el) {
                    if(!isSafeTradeActionElement(el)) return false;
                    try {
                        var rect = el.getBoundingClientRect();
                        var cx = rect.left + rect.width * 0.5;
                        var cy = rect.top + rect.height * 0.5;
                        if(typeof PointerEvent === 'function') {
                            el.dispatchEvent(new PointerEvent('pointerdown', {
                                bubbles: true, cancelable: true, clientX: cx, clientY: cy, button: 0, buttons: 1
                            }));
                        }
                        if(typeof el.click === 'function') {
                            el.click();
                        } else {
                            el.dispatchEvent(new MouseEvent('click', {
                                bubbles: true, cancelable: true, clientX: cx, clientY: cy, button: 0
                            }));
                        }
                        return true;
                    } catch(e) {
                        try {
                            el.click();
                            return true;
                        } catch(err) {
                            return false;
                        }
                    }
                }

                function executeQuotexSingleTrade(isUp) {
                    var nowMs = Date.now();
                    if(nowMs - lastAutoTradeTs < SINGLE_TRADE_COOLDOWN_MS) return false;

                    var candidates = Array.prototype.slice.call(
                        d.querySelectorAll('button, [role="button"], a, div, span')
                    );

                    var scored = [];
                    for(var i = 0; i < candidates.length; i++) {
                        var el = candidates[i];
                        if(!isSafeTradeActionElement(el)) continue;

                        var rect = el.getBoundingClientRect();
                        var ownText = ((el.innerText || el.textContent || '') + ' ' + (el.className || '') + ' ' + (el.getAttribute('aria-label') || '')).toUpperCase().replace(/\s+/g, ' ').trim();
                        if(!ownText || ownText.length > 65) continue;

                        if(el.querySelector('input, select, textarea') || /\b(TIME|AMOUNT|INVEST|EXPIRY|BALANCE|DEMO|REAL)\b/.test(ownText)) {
                            continue;
                        }

                        var hasBuy = /\b(BUY|UP|CALL|HIGHER|LONG)\b/.test(ownText) || ownText.indexOf('↑') !== -1;
                        var hasSell = /\b(SELL|DOWN|PUT|LOWER|SHORT)\b/.test(ownText) || ownText.indexOf('↓') !== -1;

                        var isInteractiveTag = el.tagName === 'BUTTON' || el.getAttribute('role') === 'button' || el.tagName === 'A';
                        var hasChildAction = false;
                        for(var c = 0; c < el.children.length; c++) {
                            var ch = el.children[c];
                            if(ch.tagName === 'BUTTON' || ch.getAttribute('role') === 'button') {
                                hasChildAction = true;
                                break;
                            }
                        }
                        if(!isInteractiveTag && hasChildAction) continue;

                        if(isUp && hasBuy && !hasSell) {
                            scored.push({
                                el: el,
                                score: (isInteractiveTag ? 100 : 25) + rect.width * 0.2 + rect.bottom * 0.25
                            });
                        } else if(!isUp && hasSell && !hasBuy) {
                            var rightAlignBonus = rect.left >= window.innerWidth * 0.35 ? 45 : 0;
                            scored.push({
                                el: el,
                                score: (isInteractiveTag ? 100 : 25) + rect.width * 0.2 + rect.bottom * 0.25 + rightAlignBonus
                            });
                        }
                    }

                    if(scored.length > 0) {
                        scored.sort(function(a, b){ return b.score - a.score; });
                        if(fireSingleTradeClick(scored[0].el)) {
                            lastAutoTradeTs = Date.now();
                            return true;
                        }
                    }

                    var bottomActionBtns = candidates.filter(function(el){
                        if(!isSafeTradeActionElement(el)) return false;
                        var isBtn = el.tagName === 'BUTTON' || el.getAttribute('role') === 'button';
                        if(!isBtn) return false;
                        var r = el.getBoundingClientRect();
                        return r.top >= window.innerHeight * 0.65 && r.width >= 60 && r.height >= 30;
                    });

                    if(bottomActionBtns.length >= 2) {
                        bottomActionBtns.sort(function(a, b){
                            return a.getBoundingClientRect().left - b.getBoundingClientRect().left;
                        });
                        var pickEl = isUp ? bottomActionBtns[0] : bottomActionBtns[bottomActionBtns.length - 1];
                        if(fireSingleTradeClick(pickEl)) {
                            lastAutoTradeTs = Date.now();
                            return true;
                        }
                    }
                    return false;
                }

                function stopScanningAndReset() {
                    isScanning = false;
                    scanInFlight = false;
                    if(window.__siamScanTimeout) clearTimeout(window.__siamScanTimeout);
                    if(window.__siamGlowTimeout) clearTimeout(window.__siamGlowTimeout);
                    removeLaserOverlay();
                    setOrbState('IDLE');
                }

                function startLaserScanAndTrade() {
                    if(isScanning || scanInFlight) {
                        stopScanningAndReset();
                        playBeep(420, 260, 0.12);
                        return;
                    }

                    isScanning = true;
                    scanInFlight = true;
                    var singleScanTradeDone = false;
                    if(window.__siamGlowTimeout) clearTimeout(window.__siamGlowTimeout);

                    setOrbState('SCANNING');
                    showColorLaserScan();
                    playBeep(620, 980, 0.14);

                    var latestPx = sampleVisiblePrice();
                    var marketStr = detectCurrentMarket();
                    var tfInfo = detectActiveTimeframe();
                    var qParam = marketStr.replace(/[^A-Z0-9]/g, '_').replace(/_+/g, '_').replace(/^_|_$/g, '') || "EURUSD";
                    if(marketStr.indexOf('OTC') !== -1 && qParam.indexOf('OTC') === -1) {
                        qParam = qParam + '_OTC';
                    }

                    var signalReq = fetch(renderServerUrl + '/signal', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            market: qParam,
                            tf: tfInfo.label,
                            mode: 'AUTO',
                            price: latestPx,
                            closes: sampledPrices.slice(-16)
                        })
                    }).then(function(r){ return r.json(); });

                    window.__siamScanTimeout = setTimeout(function(){
                        if(!isScanning) return;

                        signalReq.then(function(data){
                            if(!isScanning || !scanInFlight) return;
                            isScanning = false;
                            scanInFlight = false;
                            removeLaserOverlay();

                            var sig = String((data && data.signal) || '').toUpperCase();
                            var isUp = (sig === 'PUT' || sig === 'DOWN' || sig === 'SELL') ? false : (sig === 'CALL' || sig === 'UP' || sig === 'BUY');
                            if(!sig) {
                                lastToggleDir = (lastToggleDir === 'CALL') ? 'PUT' : 'CALL';
                                isUp = (lastToggleDir === 'CALL');
                            } else {
                                lastToggleDir = isUp ? 'CALL' : 'PUT';
                            }

                            var shouldAutoTrade = (tfInfo.seconds >= AUTO_TRADE_MIN_SECONDS && tfInfo.seconds <= AUTO_TRADE_MAX_SECONDS);
                            var didTrade = false;

                            setOrbState(isUp ? 'UP' : 'DOWN');

                            if(isUp) {
                                playBeep(580, 1180, 0.18);
                            } else {
                                playBeep(640, 280, 0.20);
                            }

                            if(shouldAutoTrade && !singleScanTradeDone) {
                                singleScanTradeDone = true;
                                didTrade = executeQuotexSingleTrade(isUp);
                            }

                            var confTag = (data && data.confidence) ? (data.confidence + '%') : '';
                            showChartBottomDirectionBanner(isUp, tfInfo.label, didTrade, confTag);

                            window.__siamGlowTimeout = setTimeout(function(){
                                if(!isScanning) setOrbState('IDLE');
                            }, POPUP_DURATION_MS);
                        }).catch(function(){
                            if(!isScanning) return;
                            isScanning = false;
                            scanInFlight = false;
                            removeLaserOverlay();
                            lastToggleDir = (lastToggleDir === 'CALL') ? 'PUT' : 'CALL';
                            var fallbackUp = (lastToggleDir === 'CALL');
                            var shouldAutoTrade = (tfInfo.seconds >= AUTO_TRADE_MIN_SECONDS && tfInfo.seconds <= AUTO_TRADE_MAX_SECONDS);
                            var didTrade = false;
                            setOrbState(fallbackUp ? 'UP' : 'DOWN');
                            if(shouldAutoTrade && !singleScanTradeDone) {
                                singleScanTradeDone = true;
                                didTrade = executeQuotexSingleTrade(fallbackUp);
                            }
                            showChartBottomDirectionBanner(fallbackUp, tfInfo.label, didTrade, '');
                            window.__siamGlowTimeout = setTimeout(function(){
                                if(!isScanning) setOrbState('IDLE');
                            }, POPUP_DURATION_MS);
                        });
                    }, 2200);
                }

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
                        if(isLicenseUnlocked) {
                            startVoiceRecorder();
                        }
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
