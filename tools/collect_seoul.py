#!/usr/bin/env python3
"""Collect Seoul public reservation programs for kid/family listings."""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple

BASE_URL = "http://openapi.seoul.go.kr:8088/{key}/json/{service}/{start}/{end}/"
SERVICES = ("ListPublicReservationEducation", "ListPublicReservationCulture")
PAGE_SIZE = 1000
SAMPLE_KEY = "sample"
DISTRICTS = {
    "강남구",
    "강동구",
    "강북구",
    "강서구",
    "관악구",
    "광진구",
    "구로구",
    "금천구",
    "노원구",
    "도봉구",
    "동대문구",
    "동작구",
    "마포구",
    "서대문구",
    "서초구",
    "성동구",
    "성북구",
    "송파구",
    "양천구",
    "영등포구",
    "용산구",
    "은평구",
    "종로구",
    "중구",
    "중랑구",
}
TARGET_KEYWORDS = ("어린이", "유아", "아동", "초등", "가족")
SOURCE_TEXT = "서울시 공공서비스예약(서울 열린데이터광장, 공공누리 1유형)"
KST = dt.timezone(dt.timedelta(hours=9))


def read_api_key(project_root: Path) -> Tuple[str, str]:
    key_file = project_root / "config" / "seoul_api_key.txt"
    if not key_file.exists():
        return SAMPLE_KEY, "sample"

    first_line = key_file.read_text(encoding="utf-8").splitlines()
    if not first_line:
        return SAMPLE_KEY, "sample"

    key = first_line[0].strip()
    if not key:
        return SAMPLE_KEY, "sample"
    return key, "real"


def get_json(url: str) -> Dict[str, Any]:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)


def parse_open_end_date(value: str) -> dt.date | None:
    if not value:
        return None
    match = re.search(r"(\d{4})[-.]?(\d{2})[-.]?(\d{2})", value)
    if not match:
        return None
    y, m, d = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def norm(value: Any) -> Any:
    if isinstance(value, str):
        return html.unescape(value).strip()
    return value


def fetch_service_rows(key: str, service: str, key_type: str) -> List[Dict[str, Any]]:
    start = 1
    total_count = None
    rows: List[Dict[str, Any]] = []

    while True:
        if key_type == "sample":
            end = 5
        else:
            end = start + PAGE_SIZE - 1
        url = BASE_URL.format(key=key, service=service, start=start, end=end)
        payload = get_json(url)

        data = payload.get(service, {})
        result = data.get("RESULT", {})
        code = result.get("CODE")
        if code and code != "INFO-000":
            message = result.get("MESSAGE", "API error")
            raise RuntimeError(f"{service}: {message} ({code})")

        if total_count is None:
            total_count = int(data.get("list_total_count", 0))

        chunk = data.get("row", []) or []
        rows.extend(chunk)

        if key_type == "sample":
            break

        if total_count == 0 or end >= total_count or not chunk:
            break
        start = end + 1

    return rows


def is_target_item(item: Dict[str, Any], today: dt.date) -> bool:
    target = norm(item.get("USETGTINFO", "")) or ""
    if not any(keyword in target for keyword in TARGET_KEYWORDS):
        return False

    status = norm(item.get("SVCSTATNM", ""))
    if status == "접수종료":
        return False

    open_end = parse_open_end_date(str(norm(item.get("SVCOPNENDDT", "")) or ""))
    if open_end is not None and open_end < today:
        return False

    return True


def normalize_area(area: Any) -> str:
    text = str(norm(area) or "")
    if text in DISTRICTS:
        return text
    return "서울 전체"


def map_item(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "svcid": norm(item.get("SVCID", "")),
        "name": norm(item.get("SVCNM", "")),
        "status": norm(item.get("SVCSTATNM", "")),
        "area": normalize_area(item.get("AREANM", "")),
        "place": norm(item.get("PLACENM", "")),
        "target": norm(item.get("USETGTINFO", "")),
        "pay": norm(item.get("PAYATNM", "")),
        "minclass": norm(item.get("MINCLASSNM", "")),
        "rcpt_begin": norm(item.get("RCPTBGNDT", "")),
        "rcpt_end": norm(item.get("RCPTENDDT", "")),
        "open_begin": norm(item.get("SVCOPNBGNDT", "")),
        "open_end": norm(item.get("SVCOPNENDDT", "")),
        "time_min": norm(item.get("V_MIN", "")),
        "time_max": norm(item.get("V_MAX", "")),
        "tel": norm(item.get("TELNO", "")),
        "url": norm(item.get("SVCURL", "")),
        "img": norm(item.get("IMGURL", "")),
        "x": norm(item.get("X", "")),
        "y": norm(item.get("Y", "")),
    }


def save_json_atomic(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temp_path.replace(path)


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    key, key_type = read_api_key(project_root)
    today = dt.datetime.now(KST).date()
    fetched_at = dt.datetime.now(KST).isoformat(timespec="seconds")

    try:
        all_rows: List[Dict[str, Any]] = []
        for service in SERVICES:
            all_rows.extend(fetch_service_rows(key, service, key_type))

        filtered = [map_item(item) for item in all_rows if is_target_item(item, today)]
        output = {
            "fetched_at": fetched_at,
            "source": SOURCE_TEXT,
            "key_type": key_type,
            "total_seen": len(all_rows),
            "items": filtered,
        }

        output_file = project_root / "data" / "seoul_programs.json"
        save_json_atomic(output_file, output)

        print(f"received={len(all_rows)} filtered={len(filtered)}")
        print(f"saved={output_file}")
        return 0
    except urllib.error.URLError as exc:
        print(f"ERROR: API request failed: {exc}", file=sys.stderr)
        return 1
    except (ValueError, KeyError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover
        print(f"ERROR: unexpected failure: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
