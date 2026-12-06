import csv
import email.utils
import html
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
import feedparser
from flask import Flask, jsonify, render_template

BASE_DIR = Path(__file__).resolve().parent
HISTORICAL_CSV = BASE_DIR / "DATA" / "MAIN DATASET" / "historical_cybercrime_totals_updated.csv"
FORECASTS_JSON = BASE_DIR / "output" / "forecasts.json"
BEST_MODEL_CSV = BASE_DIR / "output" / "best_model_by_location.csv"
SUBCAT_FORECASTS_CSV = BASE_DIR / "output" / "subcategories" / "subcategory_forecasts.csv"
SUBCAT_METRICS_CSV = BASE_DIR / "output" / "subcategories" / "subcategory_model_metrics.csv"
NEWS_FALLBACK_JSON = BASE_DIR / "DATA" / "news_fallback.json"

NEWS_CACHE_TTL_SECONDS = 3 * 60 * 60
RSS_SOURCES = [
    ("ET CISO", "https://ciso.economictimes.indiatimes.com/rss/topstories"),
    ("The Hindu Technology", "https://www.thehindu.com/sci-tech/technology/feeder/default.rss"),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews"),
]
RELEVANCE_KEYWORDS = (
    "scam",
    "fraud",
    "phishing",
    "cybercrime",
    "cyber crime",
    "upi",
    "ransomware",
    "data breach",
    "cyber attack",
    "cyberattack",
    "hacking",
    "hacker",
    "cybersecurity",
    "malware",
)

_NEWS_CACHE = []
_NEWS_LAST_REFRESH = 0.0

app = Flask(__name__)


def _parse_float(val):
    if val is None or str(val).strip() == "":
        return None
    try:
        return float(val)
    except ValueError:
        return None


def _parse_int(val):
    if val is None or str(val).strip() == "":
        return None
    try:
        return int(float(val))
    except ValueError:
        return None


def _load_best_models():
    models = {}
    if not BEST_MODEL_CSV.exists():
        return models
    with BEST_MODEL_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            loc = row.get("location")
            if loc:
                models[loc] = {
                    "selected_model": row.get("selected_model") or None,
                    "selection_status": row.get("selection_status") or None,
                    "recent_5_year_WAPE_percent": _parse_float(row.get("recent_5_year_WAPE_percent")),
                    "full_period_WAPE_percent": _parse_float(row.get("full_period_WAPE_percent")),
                    "yearly_wins": _parse_int(row.get("yearly_wins")),
                    "test_years": _parse_int(row.get("test_years")),
                }
    return models


def load_locations():
    if not FORECASTS_JSON.exists():
        raise FileNotFoundError(f"Forecasts file not found: {FORECASTS_JSON}")

    with FORECASTS_JSON.open("r", encoding="utf-8") as f:
        forecast_records = json.load(f)

    best_models = _load_best_models()
    by_loc = {}
    for rec in forecast_records:
        loc = rec.get("location")
        if not loc:
            continue
        if loc not in by_loc:
            bm = best_models.get(loc, {})
            by_loc[loc] = {
                "location": loc,
                "selected_model": bm.get("selected_model") or rec.get("selected_model"),
                "damping_factor": rec.get("damping_factor"),
                "recent_5_year_WAPE_percent": bm.get("recent_5_year_WAPE_percent"),
                "forecasts": {},
            }
        by_loc[loc]["forecasts"][str(rec["year"])] = int(rec["forecast"])

    locations = list(by_loc.values())
    locations.sort(key=lambda item: (0 if item["location"] == "All India" else 1, item["location"]))
    return locations


def load_location_series(location_name):
    if not HISTORICAL_CSV.exists():
        raise FileNotFoundError(f"Historical dataset not found: {HISTORICAL_CSV}")
    if not FORECASTS_JSON.exists():
        raise FileNotFoundError(f"Forecasts file not found: {FORECASTS_JSON}")

    historical = []
    with HISTORICAL_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("state") == location_name:
                val = _parse_int(row.get("reported_total"))
                yr = _parse_int(row.get("year"))
                if yr is not None and val is not None:
                    historical.append({
                        "year": yr,
                        "value": val,
                        "source": row.get("source", ""),
                    })
    historical.sort(key=lambda item: item["year"])

    with FORECASTS_JSON.open("r", encoding="utf-8") as f:
        forecast_records = json.load(f)

    forecast = []
    selected_model = None
    damping_factor = None
    for rec in forecast_records:
        if rec.get("location") == location_name:
            forecast.append({
                "year": int(rec["year"]),
                "value": int(rec["forecast"]),
            })
            selected_model = rec.get("selected_model")
            damping_factor = rec.get("damping_factor")
    forecast.sort(key=lambda item: item["year"])

    if not forecast:
        return None

    best_models = _load_best_models()
    metrics = best_models.get(location_name, {})

    return {
        "location": location_name,
        "historical": historical,
        "forecast": forecast,
        "selected_model": metrics.get("selected_model") or selected_model,
        "damping_factor": damping_factor,
        "metrics": {
            "selection_status": metrics.get("selection_status"),
            "recent_5_year_WAPE_percent": metrics.get("recent_5_year_WAPE_percent"),
            "full_period_WAPE_percent": metrics.get("full_period_WAPE_percent"),
            "yearly_wins": metrics.get("yearly_wins"),
            "test_years": metrics.get("test_years"),
        },
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/locations")
def api_locations():
    try:
        return jsonify({"locations": load_locations()})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/forecast/<path:location_name>")
def api_forecast_location(location_name):
    try:
        data = load_location_series(location_name)
        if data is None:
            return jsonify({"error": f"Location not found: {location_name}"}), 404
        return jsonify(data)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/all-india")
def api_all_india():
    return api_forecast_location("All India")


def _parse_bool(val):
    return str(val).strip().lower() == "true"


def _readable_category(cat):
    if not cat:
        return ""
    if ")-" in cat:
        return cat.split(")-", 1)[1].strip()
    return cat.strip()


def _load_subcat_metrics():
    """Index metrics by (location, category, model) to avoid duplicate joins."""
    metrics = {}
    if not SUBCAT_METRICS_CSV.exists():
        return metrics
    with SUBCAT_METRICS_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row.get("location"), row.get("category"), row.get("model"))
            metrics[key] = {
                "observations": _parse_int(row.get("observations")),
                "mae": _parse_float(row.get("mae")),
                "wape": _parse_float(row.get("wape")),
                "recent_mae": _parse_float(row.get("recent_mae")),
                "recent_wape": _parse_float(row.get("recent_wape")),
                "test_origins": _parse_int(row.get("test_origins")),
                "test_years": row.get("test_years") or None,
            }
    return metrics


@app.route("/api/subcategories/locations")
def api_subcat_locations():
    try:
        if not SUBCAT_FORECASTS_CSV.exists():
            return jsonify({"error": f"Subcategory forecasts file not found: {SUBCAT_FORECASTS_CSV}"}), 500
        by_loc = {}
        with SUBCAT_FORECASTS_CSV.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                loc = row.get("location")
                cat = row.get("category")
                if loc and cat:
                    by_loc.setdefault(loc, set()).add(cat)
        locations = [{"location": loc, "subcategory_count": len(cats)} for loc, cats in by_loc.items()]
        locations.sort(key=lambda item: (0 if item["location"] == "All India" else 1, item["location"]))
        return jsonify({"locations": locations})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/subcategories/forecast/<path:location_name>")
def api_subcat_forecast(location_name):
    try:
        if not SUBCAT_FORECASTS_CSV.exists():
            return jsonify({"error": f"Subcategory forecasts file not found: {SUBCAT_FORECASTS_CSV}"}), 500
        metrics_map = _load_subcat_metrics()
        by_cat = {}
        with SUBCAT_FORECASTS_CSV.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("location") != location_name:
                    continue
                cat = row.get("category")
                if not cat:
                    continue
                selected_model = row.get("selected_model") or None
                if cat not in by_cat:
                    m = metrics_map.get((location_name, cat, selected_model), {})
                    by_cat[cat] = {
                        "parent_crime_type": row.get("parent_crime_type") or "",
                        "category": cat,
                        "readable_name": _readable_category(cat),
                        "selected_model": selected_model,
                        "backtest_origins": _parse_int(row.get("backtest_origins")),
                        "confidence": row.get("confidence") or "unavailable",
                        "zero_history": _parse_bool(row.get("zero_history")),
                        "damping_factor": _parse_float(row.get("damping_factor")),
                        "forecasts": [],
                        "metrics": {
                            "observations": m.get("observations"),
                            "mae": m.get("mae"),
                            "wape": m.get("wape"),
                            "recent_mae": m.get("recent_mae"),
                            "recent_wape": m.get("recent_wape"),
                            "test_origins": m.get("test_origins"),
                            "test_years": m.get("test_years"),
                        },
                    }
                yr = _parse_int(row.get("year"))
                val = _parse_int(row.get("forecast"))
                if yr is not None and val is not None:
                    by_cat[cat]["forecasts"].append({"year": yr, "value": val})

        if not by_cat:
            return jsonify({"error": f"No subcategory forecasts found for: {location_name}"}), 404

        subcategories = list(by_cat.values())
        for sub in subcategories:
            sub["forecasts"].sort(key=lambda x: x["year"])
        subcategories.sort(key=lambda x: (x["parent_crime_type"], x["readable_name"]))
        return jsonify({"location": location_name, "subcategories": subcategories})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


def _clean_summary(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 240:
        return text[:237].rstrip() + "..."
    return text


def _canonical_url(url):
    if not url:
        return ""
    parsed = urllib.parse.urlsplit(url.strip())
    return urllib.parse.urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"), "", ""))


def _parse_pub_datetime(entry):
    if getattr(entry, "published_parsed", None):
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
    if getattr(entry, "updated_parsed", None):
        return datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
    raw = entry.get("published") or entry.get("updated") or ""
    if raw:
        try:
            dt = email.utils.parsedate_to_datetime(raw)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return datetime(1970, 1, 1, tzinfo=timezone.utc)


def _categorize_article(text_lower):
    categories = []
    if any(k in text_lower for k in ("phishing", "smishing", "vishing", "spoof")):
        categories.append("Phishing")
    if any(k in text_lower for k in ("upi", "qr code", "payment fraud", "digital payment")):
        categories.append("UPI Scams")
    if "ransomware" in text_lower:
        categories.append("Ransomware")
    if any(k in text_lower for k in ("data breach", "leak", "exposed records", "stolen data")):
        categories.append("Data Breach")
    if any(k in text_lower for k in ("advisory", "cert-in", "cert", "government", "ministry", "police", "rbi", "cbi")):
        categories.append("Government Advisory")
    if not categories:
        categories.append("General Cybersecurity")
    return categories


def _load_news_fallback():
    if not NEWS_FALLBACK_JSON.exists():
        return []
    try:
        with NEWS_FALLBACK_JSON.open("r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def _extract_rss_image(entry):
    """Extract thumbnail URL from RSS entry metadata only (media:content, media:thumbnail, enclosure)."""
    for item in entry.get("media_content") or []:
        url = (item.get("url") or "").strip()
        if url and (not item.get("type") or str(item.get("type")).startswith("image/")):
            return url

    for item in entry.get("media_thumbnail") or []:
        url = (item.get("url") or "").strip()
        if url:
            return url

    for item in entry.get("enclosures") or []:
        url = (item.get("href") or item.get("url") or "").strip()
        if url and (not item.get("type") or str(item.get("type")).startswith("image/")):
            return url

    return None


def refresh_news_cache():
    global _NEWS_CACHE, _NEWS_LAST_REFRESH
    collected = []
    seen_urls = set()

    for source_name, feed_url in RSS_SOURCES:
        try:
            req = urllib.request.Request(feed_url, headers={"User-Agent": "ScamCast/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw_xml = resp.read()
            parsed = feedparser.parse(raw_xml)
            for entry in getattr(parsed, "entries", []):
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = _clean_summary(entry.get("summary") or entry.get("description") or "")
                combined_lower = f"{title} {summary}".lower()

                if not title or not link:
                    continue
                if not any(kw in combined_lower for kw in RELEVANCE_KEYWORDS):
                    continue

                canon = _canonical_url(link)
                if canon in seen_urls:
                    continue
                seen_urls.add(canon)

                dt = _parse_pub_datetime(entry)
                collected.append({
                    "_sort_ts": dt.timestamp(),
                    "title": title,
                    "link": link,
                    "source": source_name,
                    "published_date": dt.isoformat(),
                    "summary": summary,
                    "category": _categorize_article(combined_lower),
                    "image": _extract_rss_image(entry),
                })
        except Exception:
            continue

    if collected:
        collected.sort(key=lambda item: item["_sort_ts"], reverse=True)
        for item in collected:
            item.pop("_sort_ts", None)
        _NEWS_CACHE = collected
        _NEWS_LAST_REFRESH = time.time()
        return True

    if not _NEWS_CACHE:
        _NEWS_CACHE = _load_news_fallback()
    return False


@app.route("/api/news")
def api_news():
    if not _NEWS_CACHE or (time.time() - _NEWS_LAST_REFRESH) > NEWS_CACHE_TTL_SECONDS:
        refresh_news_cache()
    return jsonify(_NEWS_CACHE)


refresh_news_cache()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
