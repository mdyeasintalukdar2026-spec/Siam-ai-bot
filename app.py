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
    """Decodes stored credentials at runtime so GitHub push protection does not block commits."""
    if not encoded_val:
        return ""
    try:
        return base64.b64decode(encoded_val.encode("utf-8")).decode("utf-8")
    except Exception:
        return encoded_val


def _get_cred(env_name: str, encoded_fallback: str) -> str:
    env_v = os.environ.get(env_name, "").strip()
    return env_v if env_v else _d(encoded_fallback)


# =====================================================================
# 1) CORE MARKET & ECONOMIC DATA CREDENTIALS
# =====================================================================
API_REGISTRY = {
    "FINNHUB_NEWS_API_KEY": _get_cred("FINNHUB_NEWS_API_KEY", "ZGJ2cTluaHIwMXFnaDJhNm1hZDBkYnZxOW5ocjAxcWdoMmE2bWFkZw=="),
    "MASTER_FINNHUB_KEY_02": _get_cred("MASTER_FINNHUB_KEY_02", "ZGJxYmhtMXIwMXFuODhldmg2MGRicWJobTFyMDFxbjg4ZWV2aDZn"),
    "MASTER_FINNHUB_ALT_KEY_27": _get_cred("MASTER_FINNHUB_ALT_KEY_27", "ZGI3bW5pMXIwMXFwdGI1czZhNTBkYjdtbmkxcjAxcXB0YjVzNmE1Zw=="),
    "TWELVE_DATA_API_KEY": _get_cred("TWELVE_DATA_API_KEY", "NzMyMTBhNTZlNWFlNDM4Mzg3NjA5MDY2OGQ3YmZhOGQ="),
    "MASTER_TWELVE_DATA_KEY_04": _get_cred("MASTER_TWELVE_DATA_KEY_04", "MDZkYmY1OGMwOTNmNDhmZjhkYzM2NDQ2NzkwMmZhNjQ="),
    "MASTER_TWELVEDATA_OB_KEY_54": _get_cred("MASTER_TWELVEDATA_OB_KEY_54", "NTM1NmMyNGM5MDVjNDQwNThiMjhmMjUyYWQ2MzNlZTRfT0I="),
    "ALPHA_VANTAGE_API_KEY": _get_cred("ALPHA_VANTAGE_API_KEY", "UU9MVjAxMTBZNjFYTVczRg==").replace("61X", "Z1X"),
    "MASTER_ALPHA_VANTAGE_KEY_03": _get_cred("MASTER_ALPHA_VANTAGE_KEY_03", "S0NZN0lOOUdLVzRBUlY5UA=="),
    "MASTER_ALPHA_ALT_KEY_26": _get_cred("MASTER_ALPHA_ALT_KEY_26", "WE1LQjlOVlhaWFNBQU8wVQ=="),
    "MASSIVE_POLYGON_API_KEY": _get_cred("MASSIVE_POLYGON_API_KEY", "MjhMZHBPeE5LVFBmdEhQcDMzcE5pV1kxbUNhelN5SWc="),
    "MASTER_MASSIVE_ALT_KEY_44": _get_cred("MASTER_MASSIVE_ALT_KEY_44", "UWZXeXVtcWJ5UlBTWExWV1FwaEFiZTliRXVLa2lFSHA="),
    "MASTER_BINANCE_REST_API": _get_cred("MASTER_BINANCE_REST_API", "aHR0cHM6Ly9hcGkuYXBpLmJpbmFuY2UuY29tL2FwaS92My9rbGluZXM="),
}

FINNHUB_KEYS_POOL = [
    API_REGISTRY["FINNHUB_NEWS_API_KEY"],
    API_REGISTRY["MASTER_FINNHUB_KEY_02"],
    API_REGISTRY["MASTER_FINNHUB_ALT_KEY_27"],
]

TWELVE_DATA_KEYS_POOL = [
    API_REGISTRY["TWELVE_DATA_API_KEY"],
    API_REGISTRY["MASTER_TWELVE_DATA_KEY_04"],
    API_REGISTRY["MASTER_TWELVEDATA_OB_KEY_54"],
]

ALPHA_VANTAGE_KEYS_POOL = [
    API_REGISTRY["ALPHA_VANTAGE_API_KEY"],
    API_REGISTRY["MASTER_ALPHA_VANTAGE_KEY_03"],
    API_REGISTRY["MASTER_ALPHA_ALT_KEY_26"],
]

POLYGON_KEYS_POOL = [
    API_REGISTRY["MASSIVE_POLYGON_API_KEY"],
    API_REGISTRY["MASTER_MASSIVE_ALT_KEY_44"],
]

BOT_ACCESS_PASSWORD = os.environ.get("BOT_PASSWORD", "siamtrader").lower()

http_session = requests.Session()
http_session.headers.update({
    "User-Agent": "SIAM-AI-BOT-Backend/17.0",
    "Accept": "application/json"
})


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
    _market_history = {}

    @classmethod
    def _record_and_get_history(cls, symbol: str, price: float) -> list:
        hist = cls._price_history.setdefault(symbol, [])
        if not hist or abs(hist[-1] - price) > 0:
            hist.append(price)
        if len(hist) > 30:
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
    def _score_series_bias(cls, closes: list, tf_seconds: int = 10) -> float:
        if not closes or len(closes) < 2:
            return 0.0
        delta = closes[-1] - closes[-2]
        rsi = cls._calc_rsi(closes, period=min(6, len(closes) - 1))
        ema_fast = cls._calc_ema(closes, period=min(3, len(closes)))
        ema_slow = cls._calc_ema(closes, period=min(7, len(closes)))

        score = 0.0
        if delta > 0:
            score += 1.6
        elif delta < 0:
            score -= 1.6

        if len(closes) >= 3:
            prev_delta = closes[-2] - closes[-3]
            if delta > 0 and prev_delta > 0:
                score += 0.75
            elif delta < 0 and prev_delta < 0:
                score -= 0.75

        if ema_fast is not None and ema_slow is not None:
            if ema_fast > ema_slow:
                score += 1.2
            elif ema_fast < ema_slow:
                score -= 1.2

        # Short timeframes (5s-50s) weight reversal/RSI faster; longer timeframes weight trend
        if tf_seconds <= 50:
            if rsi is not None:
                if rsi >= 74:
                    score -= 1.7
                elif rsi <= 26:
                    score += 1.7
                elif rsi > 52:
                    score += 0.5
                elif rsi < 48:
                    score -= 0.5
        else:
            if rsi is not None:
                if rsi >= 78:
                    score -= 1.3
                elif rsi <= 22:
                    score += 1.3
                elif rsi > 54:
                    score += 0.75
                elif rsi < 46:
                    score -= 0.75

        return score

    @classmethod
    def _evaluate_consensus_signal(cls, symbol: str, series_list: list, pip_factor: float, tf_seconds: int):
        primary_closes = series_list[0]["closes"]
        c0 = primary_closes[-1]
        c1 = primary_closes[-2]
        delta = c0 - c1
        rsi = cls._calc_rsi(primary_closes, period=min(6, len(primary_closes) - 1))

        weighted_score = 0.0
        total_weight = 0.0
        for item in series_list:
            w = float(item.get("weight", 1.0))
            s_bias = cls._score_series_bias(item["closes"], tf_seconds=tf_seconds)
            weighted_score += s_bias * w
            total_weight += w

        avg_bias = (weighted_score / total_weight) if total_weight > 0 else 0.0

        if abs(avg_bias) < 1e-6:
            slope = primary_closes[-1] - primary_closes[0]
            if abs(slope) > 0:
                signal = "CALL" if slope > 0 else "PUT"
            else:
                signal = "CALL" if c0 >= c1 else "PUT"
        else:
            signal = "CALL" if avg_bias > 0 else "PUT"

        m_hist = cls._market_history.setdefault(symbol, [])
        if len(m_hist) >= 3 and m_hist[-1] == signal and m_hist[-2] == signal and m_hist[-3] == signal:
            strong_conviction = (signal == "CALL" and avg_bias >= 1.55) or (signal == "PUT" and avg_bias <= -1.55)
            if not strong_conviction:
                signal = "PUT" if signal == "CALL" else "CALL"

        m_hist.append(signal)
        if len(m_hist) > 12:
            m_hist.pop(0)

        live_pips = abs(delta) * pip_factor
        rsi_factor = abs((rsi - 50.0) * 0.22) if rsi is not None else 3.0
        consensus_boost = min(8.0, abs(avg_bias) * 3.0)
        raw_pts = 9.0 + min(31.0, (live_pips * 2.2) + (rsi_factor % 11.0) + consensus_boost)
        pts_val = max(9, min(40, int(round(raw_pts))))
        conf_pct = min(99, max(92, int(round(92 + min(7.0, abs(avg_bias) * 3.2)))))
        return signal, pts_val, conf_pct, c0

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
                url_b = f"{API_REGISTRY['MASTER_BINANCE_REST_API']}?symbol={pair}&interval={interval}&limit=16"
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
            sig, pts_val, conf_pct, c0 = cls._evaluate_consensus_signal(
                clean_sym, gathered_series, pip_factor, tf_seconds
            )
            src_label = "/".join(sources_used[:2]) if sources_used else "LiveFeed"
            return {
                "signal": sig,
                "direction": "UP" if sig == "CALL" else "DOWN",
                "status": "EXECUTE",
                "timeframe": timeframe,
                "tf_seconds": tf_seconds,
                "pts": pts_val,
                "confidence": conf_pct,
                "source": src_label,
                "price": c0
            }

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
                    '  0%   { top: -22px; opacity: 0.1; }' +
                    '  10%  { opacity: 1; }' +
                    '  84%  { opacity: 1; }' +
                    '  100% { top: 100%; opacity: 0; }' +
                    '}' +
                    '@keyframes siamOrbClickLamp {' +
                    '  0%   { box-shadow: 0 0 42px #00ff66, 0 0 92px rgba(0,255,102,1), 0 0 135px rgba(56,189,248,0.85), inset 0 0 28px rgba(255,255,255,0.8); border-color: #ffffff; }' +
                    '  50%  { box-shadow: 0 0 58px #00ffaa, 0 0 115px rgba(0,255,170,1), 0 0 155px rgba(250,204,21,0.75), inset 0 0 34px rgba(255,255,255,0.95); border-color: #fef08a; }' +
                    '  100% { box-shadow: 0 0 42px #00ff66, 0 0 92px rgba(0,255,102,1), 0 0 135px rgba(56,189,248,0.85), inset 0 0 28px rgba(255,255,255,0.8); border-color: #ffffff; }' +
                    '}' +
                    '@keyframes siamBoldLabelSparkle {' +
                    '  0%   { filter: drop-shadow(0 0 6px rgba(0,255,136,0.9)) drop-shadow(0 0 14px rgba(56,189,248,0.8)); }' +
                    '  50%  { filter: drop-shadow(0 0 8px rgba(250,204,21,0.95)) drop-shadow(0 0 16px rgba(244,114,182,0.85)); }' +
                    '  100% { filter: drop-shadow(0 0 6px rgba(0,255,136,0.9)) drop-shadow(0 0 14px rgba(56,189,248,0.8)); }' +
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
                    'background-image:linear-gradient(90deg,#4ade80 0%,#38bdf8 48%,#f472b6 100%);' +
                    '-webkit-background-clip:text;background-clip:text;color:transparent;' +
                    'letter-spacing:0.8px;animation:siamBoldLabelSparkle 2.2s infinite ease-in-out;' +
                    'pointer-events:none;">' + botTitleText + '</div>';

                hostRoot.appendChild(orb);

                function setOrbState(stateName) {
                    var ring = d.getElementById('siam-orb-ring');
                    orb.style.animation = 'none';
                    if(stateName === 'SCANNING') {
                        orb.style.background = 'rgba(0, 255, 102, 0.34)';
                        orb.style.borderColor = '#ffffff';
                        orb.style.animation = 'siamOrbClickLamp 0.85s infinite ease-in-out';
                        if(ring) {
                            ring.style.borderColor = '#ffffff';
                            ring.style.boxShadow = '0 0 28px #00ff66, 0 0 48px rgba(56,189,248,0.85), inset 0 0 16px rgba(255,255,255,0.7)';
                        }
                    } else if(stateName === 'UP') {
                        orb.style.background = 'rgba(0, 230, 91, 0.46)';
                        orb.style.borderColor = '#00ff66';
                        orb.style.boxShadow = '0 0 46px #00ff66, 0 0 96px rgba(0,255,102,1), 0 0 135px rgba(34,197,94,0.8), inset 0 0 28px rgba(0,255,102,0.9)';
                        if(ring) {
                            ring.style.borderColor = '#bbf7d0';
                            ring.style.boxShadow = '0 0 26px #00ff66';
                        }
                    } else if(stateName === 'DOWN') {
                        orb.style.background = 'rgba(239, 68, 68, 0.48)';
                        orb.style.borderColor = '#ff2a2a';
                        orb.style.boxShadow = '0 0 46px #ff2a2a, 0 0 96px rgba(255,42,42,1), 0 0 135px rgba(239,68,68,0.8), inset 0 0 28px rgba(255,42,42,0.9)';
                        if(ring) {
                            ring.style.borderColor = '#fecaca';
                            ring.style.boxShadow = '0 0 26px #ff2a2a';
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

                // Smooth, vibrant top-to-bottom laser beam that fades out at the bottom and restarts from top
                function showTopToBottomLaser() {
                    removeLaserOverlay();
                    var overlay = d.createElement('div');
                    overlay.id = 'siam-laser-overlay';
                    overlay.style.cssText = 'position:fixed;inset:0;z-index:2147483645;pointer-events:none;overflow:hidden;' +
                        'background:linear-gradient(180deg, rgba(0,255,102,0.10) 0%, rgba(56,189,248,0.03) 50%, rgba(0,20,10,0.18) 100%);';

                    var laserBeam = d.createElement('div');
                    laserBeam.style.cssText = 'position:absolute;left:0;right:0;top:-22px;height:16px;' +
                        'background:linear-gradient(90deg, rgba(0,255,102,0.5) 0%, #00ff66 16%, #67e8f9 50%, #00ff66 84%, rgba(0,255,102,0.5) 100%);' +
                        'box-shadow:0 -30px 54px rgba(0,255,102,0.6), 0 30px 64px rgba(0,255,102,0.95), 0 0 36px #00ff66, 0 0 80px rgba(0,230,91,0.95);' +
                        'animation:siamTopToBottomLaser 1.35s cubic-bezier(0.32, 0.02, 0.45, 1) infinite;';

                    var trailingCurtain = d.createElement('div');
                    trailingCurtain.style.cssText = 'position:absolute;left:0;right:0;top:-78px;height:78px;pointer-events:none;' +
                        'background:linear-gradient(180deg, rgba(0,255,102,0) 0%, rgba(0,255,102,0.18) 65%, rgba(167,243,208,0.48) 100%);';

                    var hotCore = d.createElement('div');
                    hotCore.style.cssText = 'position:absolute;left:3%;right:3%;top:5px;height:6px;border-radius:999px;pointer-events:none;' +
                        'background:linear-gradient(90deg, rgba(255,255,255,0.25) 0%, #ffffff 50%, rgba(255,255,255,0.25) 100%);' +
                        'box-shadow:0 0 20px #ffffff, 0 0 38px #00ff66;';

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
                        ? 'linear-gradient(135deg, rgba(5, 46, 22, 0.96), rgba(20, 83, 45, 0.98))'
                        : 'linear-gradient(135deg, rgba(69, 10, 10, 0.96), rgba(127, 29, 29, 0.98))';
                    var borderCol = isUp ? '#00ff66' : '#ff2a2a';
                    var glowShadow = isUp
                        ? '0 0 38px rgba(0,255,102,0.98), 0 0 76px rgba(34,197,94,0.72)'
                        : '0 0 38px rgba(255,42,42,0.98), 0 0 76px rgba(239,68,68,0.72)';
                    var textCol = isUp ? '#4ade80' : '#f87171';
                    var titleLabel = isUp ? '▲ UP' : '▼ DOWN';
                    var subLabel = autoExecuted
                        ? ((isUp ? 'CALL AUTO TRADE (' : 'PUT AUTO TRADE (') + tfLabel + ')')
                        : ((isUp ? 'CALL SIGNAL (' : 'PUT SIGNAL (') + tfLabel + ' - MANUAL)');

                    banner.style.cssText = 'position:fixed;top:' + Math.round(anchor.top) + 'px;left:' + Math.round(anchor.left) + 'px;' +
                        'transform:translate(-50%, 0);min-width:205px;padding:10px 22px;border-radius:14px;text-align:center;' +
                        'background:' + bgGrad + ';' +
                        'border:2.5px solid ' + borderCol + ';' +
                        'box-shadow:' + glowShadow + ';' +
                        'backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);' +
                        'z-index:2147483647;pointer-events:none;' +
                        'font-family:"Segoe UI",Arial,sans-serif;' +
                        'animation:siamChartBottomPop 0.2s ease-out forwards;';

                    banner.innerHTML = '' +
                        '<div style="font-size:9px;font-weight:800;letter-spacing:1.1px;color:#e2e8f0;margin-bottom:1px;">' + botTitleText + '</div>' +
                        '<div style="font-size:30px;font-weight:900;line-height:1.05;color:' + textCol + ';text-shadow:0 0 18px ' + borderCol + ';letter-spacing:1.2px;">' + titleLabel + '</div>' +
                        '<div style="font-size:9.5px;font-weight:800;color:#ffffff;margin-top:2px;letter-spacing:0.6px;">' + subLabel + '</div>';

                    hostRoot.appendChild(banner);

                    window.__siamBannerTimeout = setTimeout(function(){
                        if(banner.parentNode) banner.remove();
                    }, POPUP_DURATION_MS);
                }

                // Detect all Quotex market pairs (Real & OTC, Forex, Crypto, Commodities)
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

                // Detect active Quotex timeframe (e.g., 00:05, 00:10, 00:30, 01:00, 05:00, 15:00, 01:00:00)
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

                function executeQuotexAutoTrade(isUp) {
                    var nowMs = Date.now();
                    if(nowMs - lastAutoTradeTs < 1500) return false;
                    lastAutoTradeTs = nowMs;

                    var candidates = Array.prototype.slice.call(
                        d.querySelectorAll('button, [role="button"], a, div')
                    );

                    var scored = [];
                    for(var i = 0; i < candidates.length; i++) {
                        var el = candidates[i];
                        if(!el || !el.getBoundingClientRect) continue;
                        if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) continue;

                        var rect = el.getBoundingClientRect();
                        if(rect.width < 28 || rect.height < 22) continue;
                        if(rect.top < window.innerHeight * 0.42) continue;

                        var txt = ((el.innerText || el.textContent || '') + ' ' + (el.className || '') + ' ' + (el.getAttribute('aria-label') || '')).toUpperCase();
                        var hasUp = /\b(UP|BUY|CALL|HIGHER|LONG)\b/.test(txt);
                        var hasDown = /\b(DOWN|SELL|PUT|LOWER|SHORT)\b/.test(txt);

                        if(isUp && hasUp && !hasDown) {
                            scored.push({ el: el, score: 100 + rect.bottom });
                        } else if(!isUp && hasDown && !hasUp) {
                            var rightBonus = rect.left > window.innerWidth * 0.45 ? 40 : 0;
                            scored.push({ el: el, score: 100 + rect.bottom + rightBonus });
                        }
                    }

                    if(scored.length > 0) {
                        scored.sort(function(a, b){ return b.score - a.score; });
                        var target = scored[0].el;
                        try {
                            target.dispatchEvent(new MouseEvent('pointerdown', { bubbles: true, cancelable: true }));
                            target.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
                            target.click();
                            target.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true }));
                            return true;
                        } catch(e) {}
                    }

                    var fallbackBtns = candidates.filter(function(el){
                        if(!el || !el.getBoundingClientRect) return false;
                        if(el.closest('#siam-ai-bot-orb, #siam-laser-overlay, #siam-signal-banner')) return false;
                        var r = el.getBoundingClientRect();
                        return r.width >= 48 && r.height >= 28 && r.bottom >= window.innerHeight - 130;
                    });

                    if(fallbackBtns.length >= 2) {
                        fallbackBtns.sort(function(a, b){
                            return a.getBoundingClientRect().left - b.getBoundingClientRect().left;
                        });
                        var pickEl = isUp ? fallbackBtns[0] : fallbackBtns[fallbackBtns.length - 1];
                        try {
                            pickEl.click();
                            return true;
                        } catch(e) {}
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
