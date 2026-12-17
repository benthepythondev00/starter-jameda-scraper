#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Jameda Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/jameda_cli.py
    python3 python/jameda_cli.py --specialty zahnarzt --city berlin --max-results 3 --output doctors.json --csv doctors.csv
    python3 python/jameda_cli.py --start-url "https://www.jameda.de/zahnarzt/berlin" --no-fetch-details
    python3 python/jameda_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~jameda-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/jameda-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_SPECIALTY = "zahnarzt"
DEFAULT_CITY = "berlin"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 5000
DEFAULT_DELAY_SECONDS = 2.0
MIN_DELAY_SECONDS = 1.0
MAX_DELAY_SECONDS = 10.0
DEFAULT_MEMORY_MB = 1024
MIN_MEMORY_MB = 256
MAX_MEMORY_MB = 1024
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.03
PROXY_CONFIGURATION = {
    "useApifyProxy": True,
    "apifyProxyGroups": ["RESIDENTIAL"],
    "apifyProxyCountry": "DE",
}

ACTOR_FIELDS = [
    "slug",
    "url",
    "name",
    "title_prefix",
    "specialty",
    "sub_specialties",
    "is_sponsored",
    "review_count",
    "scraped_at",
    "search_specialty",
    "search_city",
    "practice_name",
    "address",
    "street",
    "plz",
    "city",
    "district",
    "phones",
    "primary_phone",
    "insurance_types",
    "languages",
    "website",
    "opening_hours_text",
]

DERIVED_FIELDS = [
    "has_details",
    "has_phone",
    "has_address",
    "has_reviews",
    "duplicate_doctor",
    "records_returned",
    "unique_doctors",
    "with_details",
    "with_phone",
    "with_address",
    "sponsored_rows",
    "duplicate_rows",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
INT_RE = re.compile(r"^[+-]?\d+$")


def parse_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if INT_RE.match(text):
            return int(text)
    return None


def parse_float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            return None
        return number
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
        if math.isnan(number) or math.isinf(number):
            return None
        return number
    return None


def clean_slug(value: Any, label: str, default: str) -> str:
    text = str(value or "").strip().lower().strip("/")
    if not text:
        return default
    if not SLUG_RE.match(text):
        raise ValueError(
            f"{label} must be a lowercase slug such as '{default or 'mitte'}' "
            "(letters, digits, hyphens)"
        )
    return text


def clean_jameda_url(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError("start URL must not be empty")
    parsed = urlparse(text)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        raise ValueError(f"start URL must be an http or https URL: {value!r}")
    if host != "jameda.de" and not host.endswith(".jameda.de"):
        raise ValueError(f"start URL must be on jameda.de: {value!r}")
    return text


def build_input(
    specialty: Any = None,
    city: Any = None,
    district: Any = None,
    start_urls: Any = None,
    fetch_details: Any = True,
    max_results: Any = DEFAULT_MAX_RESULTS,
    delay_seconds: Any = DEFAULT_DELAY_SECONDS,
) -> Dict[str, Any]:
    """Build the Actor input with validated slugs, jameda.de URLs and clamped limits."""
    if isinstance(start_urls, str):
        start_urls = [start_urls]
    cleaned_urls: List[str] = []
    seen = set()
    for item in start_urls or []:
        url = clean_jameda_url(item)
        if url not in seen:
            seen.add(url)
            cleaned_urls.append(url)

    parsed_max = parse_int(max_results)
    max_int = DEFAULT_MAX_RESULTS if parsed_max is None else parsed_max
    max_int = max(1, min(MAX_RESULTS_LIMIT, max_int))

    parsed_delay = parse_float(delay_seconds)
    delay = DEFAULT_DELAY_SECONDS if parsed_delay is None else parsed_delay
    delay = max(MIN_DELAY_SECONDS, min(MAX_DELAY_SECONDS, delay))

    payload: Dict[str, Any] = {}
    if cleaned_urls:
        payload["startUrls"] = cleaned_urls
    else:
        payload["specialty"] = clean_slug(specialty, "specialty", DEFAULT_SPECIALTY)
        payload["city"] = clean_slug(city, "city", DEFAULT_CITY)
        district_slug = clean_slug(district, "district", "")
        if district_slug:
            payload["district"] = district_slug
    payload["fetchDetails"] = bool(fetch_details)
    payload["maxResults"] = max_int
    payload["delaySeconds"] = delay
    payload["proxyConfiguration"] = {
        "useApifyProxy": True,
        "apifyProxyGroups": ["RESIDENTIAL"],
        "apifyProxyCountry": "DE",
    }
    return payload


def max_rows(actor_input: Dict[str, Any]) -> int:
    """Upper bound on rows the Actor can save: maxResults per start URL."""
    limit = parse_int(actor_input.get("maxResults"))
    if limit is None:
        limit = 0
    urls = actor_input.get("startUrls") or []
    return max(0, min(MAX_RESULTS_LIMIT, limit)) * max(1, len(urls))


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one doctor event per allowed row."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict)):
        return bool(value)
    return True


def doctor_key(row: Any) -> Optional[str]:
    """Stable dedupe key: lowercase slug, else canonical profile URL."""
    if not isinstance(row, dict):
        return None
    slug = row.get("slug")
    if isinstance(slug, str) and slug.strip():
        return "slug:" + slug.strip().lower()
    url = row.get("url")
    if isinstance(url, str) and url.strip():
        parsed = urlparse(url.strip())
        if parsed.scheme and parsed.netloc:
            path = parsed.path.rstrip("/").lower() or "/"
            return f"url:{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"
    return None


def row_flags(row: Dict[str, Any]) -> Dict[str, Any]:
    review_count = parse_int(row.get("review_count"))
    return {
        "has_details": has_value(row.get("practice_name"))
        or has_value(row.get("address"))
        or has_value(row.get("phones")),
        "has_phone": has_value(row.get("primary_phone")) or has_value(row.get("phones")),
        "has_address": has_value(row.get("address"))
        or has_value(row.get("street"))
        or has_value(row.get("plz")),
        "has_reviews": review_count is not None and review_count > 0,
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    keys = set()
    for row in rows:
        key = doctor_key(row)
        if key:
            keys.add(key)
    return {
        "records_returned": len(rows),
        "unique_doctors": len(keys),
        "with_details": sum(1 for row in rows if row.get("has_details") is True),
        "with_phone": sum(1 for row in rows if row.get("has_phone") is True),
        "with_address": sum(1 for row in rows if row.get("has_address") is True),
        "sponsored_rows": sum(1 for row in rows if row.get("is_sponsored") is True),
        "duplicate_rows": sum(1 for row in rows if row.get("duplicate_doctor") is True),
    }


def normalize_rows(rows: Any) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived lead flags plus run totals."""
    normalized: List[Dict[str, Any]] = []
    seen = set()
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        key = doctor_key(row)
        duplicate = bool(key and key in seen)
        if key:
            seen.add(key)
        normalized.append({**row, **row_flags(row), "duplicate_doctor": duplicate})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Any) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "; ".join(str(item) for item in value)
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: csv_value(row.get(column)) for column in CSV_COLUMNS})


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-jameda-scraper/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 Jameda doctor rows returned"
    stats = run_stats(rows)
    summary = f"{stats['records_returned']} Jameda doctor row(s) returned"
    if stats["duplicate_rows"]:
        summary += f", {stats['duplicate_rows']} duplicate doctor row(s)"
    return summary


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch German doctor profiles with the Jameda Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--specialty",
        default=None,
        help=f"Medical specialty slug (default: {DEFAULT_SPECIALTY})",
    )
    parser.add_argument(
        "--city",
        default=None,
        help=f"German city slug (default: {DEFAULT_CITY})",
    )
    parser.add_argument("--district", default=None, help="Optional district slug")
    parser.add_argument(
        "--start-url",
        action="append",
        dest="start_urls",
        default=None,
        help="Direct jameda.de listing URL; repeat for several (overrides specialty and city)",
    )
    parser.add_argument(
        "--no-fetch-details",
        dest="fetch_details",
        action="store_false",
        default=True,
        help="Skip profile visits and return listing-card fields only",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help=f"Maximum rows per search URL, 1-{MAX_RESULTS_LIMIT} (default {DEFAULT_MAX_RESULTS})",
    )
    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=DEFAULT_DELAY_SECONDS,
        help=f"Polite delay between requests in seconds ({MIN_DELAY_SECONDS:g}-{MAX_DELAY_SECONDS:g}, "
        f"default {DEFAULT_DELAY_SECONDS:g})",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help=f"Apify run memory in MB ({MIN_MEMORY_MB}-{MAX_MEMORY_MB}, default {DEFAULT_MEMORY_MB})",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    try:
        payload = build_input(
            specialty=args.specialty,
            city=args.city,
            district=args.district,
            start_urls=args.start_urls,
            fetch_details=args.fetch_details,
            max_results=args.max_results,
            delay_seconds=args.delay_seconds,
        )
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if not math.isfinite(cap) or cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
