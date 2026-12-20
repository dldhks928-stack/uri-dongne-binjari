#!/usr/bin/env python3
"""전국 어린이·가족 공연/전시와 축제·행사를 공공데이터포털에서 받아 data/national.json 에 저장한다.

- 한국관광공사 국문 관광정보(KorService2): 행사정보(searchFestival2), 공통정보(detailCommon2, 공식 누리집 주소)
- 한국문화정보원 한눈에보는문화정보(cultureinfo): 기간별 목록(period2), 상세(detail2)
인증키는 config/datagokr_api_key.txt 에서 읽고 출력하지 않는다.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "national.json"
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
TODAY = NOW.date()
WINDOW_DAYS = 60
MAX_DETAIL_CALLS = 120

TOUR = "https://apis.data.go.kr/B551011/KorService2"
CULTURE = "https://apis.data.go.kr/B553457/cultureinfo"

SIDO_SHORT = {
    "서울특별시": "서울", "서울시": "서울", "서울": "서울",
    "부산광역시": "부산", "부산": "부산", "대구광역시": "대구", "대구": "대구",
    "인천광역시": "인천", "인천": "인천", "광주광역시": "광주", "광주": "광주",
    "대전광역시": "대전", "대전": "대전", "울산광역시": "울산", "울산": "울산",
    "세종특별자치시": "세종", "세종시": "세종", "세종": "세종",
    "경기도": "경기", "경기": "경기",
    "강원특별자치도": "강원", "강원도": "강원", "강원": "강원",
    "충청북도": "충북", "충북": "충북", "충청남도": "충남", "충남": "충남",
    "전북특별자치도": "전북", "전라북도": "전북", "전북": "전북",
    "전라남도": "전남", "전남": "전남",
    "경상북도": "경북", "경북": "경북", "경상남도": "경남", "경남": "경남",
    "제주특별자치도": "제주", "제주도": "제주", "제주": "제주",
}
ADULT_WORDS = ("맥주", "와인", "막걸리", "전통주", "주류", "칵테일", "위스키", "사케", "포차", "성인")
KID_WORDS = ("어린이", "키즈", "아이", "가족", "유아", "아동", "동화", "인형극", "놀이", "캐릭터", "산타", "눈썰매", "키움")
CULTURE_KEYWORDS = ("어린이", "가족", "키즈", "아동", "유아", "인형극", "동화")


def read_key() -> str:
    return (ROOT / "config" / "datagokr_api_key.txt").read_text(encoding="utf-8").strip()


KEY = read_key()


def fetch(base: str, op: str, params: Dict[str, str]) -> Tuple[Any, str]:
    url = f"{base}/{op}?" + urllib.parse.urlencode({"serviceKey": KEY, **params})
    last: Tuple[Any, str] = ("error", "")
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "uribinjari.kr collector"})
            with urllib.request.urlopen(req, timeout=40) as res:
                return res.status, res.read().decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001
            body = ""
            if hasattr(exc, "read"):
                try:
                    body = exc.read().decode("utf-8", "replace")
                except Exception:  # noqa: BLE001
                    body = ""
            last = (getattr(exc, "code", type(exc).__name__), body.replace(KEY, "<KEY>")[:300])
            time.sleep(2 + attempt * 2)
    return last


def ymd(value: str) -> str:
    value = (value or "").strip()
    return f"{value[:4]}-{value[4:6]}-{value[6:8]}" if re.fullmatch(r"\d{8}", value) else ""


def split_addr(addr: str) -> Tuple[str, str]:
    parts = (addr or "").split()
    sido = SIDO_SHORT.get(parts[0], "") if parts else ""
    sigungu = parts[1] if sido and len(parts) > 1 and sido != "세종" else ""
    return sido, sigungu


def first_url(text: str) -> str:
    match = re.search(r"https?://[^\s\"'<>]+", text or "")
    return match.group(0).rstrip(".,)") if match else ""


def has_any(text: str, words: Tuple[str, ...]) -> bool:
    return any(word in text for word in words)


def collect_festivals(log: List[str]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    page = 1
    while page <= 20:
        status, body = fetch(TOUR, "searchFestival2", {
            "MobileOS": "ETC", "MobileApp": "uribinjari", "_type": "json", "arrange": "A",
            "numOfRows": "100", "pageNo": str(page), "eventStartDate": TODAY.strftime("%Y%m%d"),
        })
        try:
            payload = json.loads(body)["response"]["body"]
        except Exception:  # noqa: BLE001
            log.append(f"축제 목록 {page}쪽 실패: {status} {body[:200]}")
            break
        items = payload.get("items") or {}
        batch = items.get("item", []) if isinstance(items, dict) else []
        rows.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    limit = TODAY + dt.timedelta(days=WINDOW_DAYS)
    result: List[Dict[str, Any]] = []
    for row in rows:
        title = str(row.get("title") or "").strip()
        start, end = ymd(str(row.get("eventstartdate") or "")), ymd(str(row.get("eventenddate") or ""))
        if not title or not start or not end:
            continue
        if end < TODAY.isoformat() or start > limit.isoformat():
            continue
        if has_any(title, ADULT_WORDS):
            continue
        addr = " ".join(part for part in (str(row.get("addr1") or "").strip(), str(row.get("addr2") or "").strip()) if part)
        sido, sigungu = split_addr(str(row.get("addr1") or ""))
        if not sido:
            continue
        image = str(row.get("firstimage") or "").strip()
        result.append({
            "id": f"tour-{row.get('contentid')}", "src": "tour", "kind": "축제·행사", "title": title,
            "start": start, "end": end, "place": "", "addr": addr, "sido": sido, "sigungu": sigungu,
            "tel": str(row.get("tel") or "").strip(), "img": image if image.startswith("https://") else "",
            "url": "", "kid": has_any(title, KID_WORDS),
        })
    return result


def xml_items(body: str) -> List[Dict[str, str]]:
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return []
    return [{child.tag: (child.text or "").strip() for child in item} for item in root.iter("item")]


def collect_culture(log: List[str]) -> List[Dict[str, Any]]:
    seen: Dict[str, Dict[str, Any]] = {}
    start = TODAY.strftime("%Y%m%d")
    end = (TODAY + dt.timedelta(days=WINDOW_DAYS)).strftime("%Y%m%d")
    for keyword in CULTURE_KEYWORDS:
        page = 1
        while page <= 10:
            status, body = fetch(CULTURE, "period2", {
                "PageNo": str(page), "numOfrows": "100", "from": start, "to": end, "keyword": keyword,
            })
            batch = xml_items(body)
            if not batch and "<resultCode>00" not in body:
                log.append(f"문화정보 '{keyword}' {page}쪽 실패: {status} {body[:200]}")
                break
            for row in batch:
                seq = row.get("seq", "")
                title = row.get("title", "")
                s, e = ymd(row.get("startDate", "")), ymd(row.get("endDate", ""))
                sido = SIDO_SHORT.get(row.get("area", ""), "")
                if not seq or not title or not s or not e or not sido or e < TODAY.isoformat():
                    continue
                if has_any(title, ADULT_WORDS):
                    continue
                thumb = row.get("thumbnail", "")
                if thumb.startswith("http://www.culture.go.kr/"):
                    thumb = "https://" + thumb[len("http://"):]
                kind = "전시" if row.get("realmName") == "전시" or row.get("serviceName") == "전시" else "공연"
                seen[seq] = {
                    "id": f"culture-{seq}", "src": "culture", "kind": kind, "genre": row.get("realmName", ""),
                    "title": title, "start": s, "end": e, "place": row.get("place", ""), "addr": "",
                    "sido": sido, "sigungu": "" if sido == "세종" else row.get("sigungu", ""), "tel": "",
                    "img": thumb if thumb.startswith("https://") else "", "url": "", "kid": True,
                }
            if len(batch) < 100:
                break
            page += 1
    return list(seen.values())


def add_details(items: List[Dict[str, Any]], old: Dict[str, Dict[str, Any]], log: List[str]) -> int:
    calls = 0
    for item in items:
        prev = old.get(item["id"])
        if prev and prev.get("detail_done"):
            for field in ("url", "price", "tel", "addr", "detail_done"):
                if prev.get(field) and not item.get(field):
                    item[field] = prev[field]
            continue
        if calls >= MAX_DETAIL_CALLS:
            continue
        calls += 1
        if item["src"] == "tour":
            status, body = fetch(TOUR, "detailCommon2", {
                "MobileOS": "ETC", "MobileApp": "uribinjari", "_type": "json", "contentId": item["id"].split("-", 1)[1],
            })
            try:
                rows = json.loads(body)["response"]["body"]["items"]
                row = rows["item"][0] if isinstance(rows, dict) and rows.get("item") else {}
            except Exception:  # noqa: BLE001
                log.append(f"축제 상세 실패 {item['id']}: {status} {body[:120]}")
                continue
            item["url"] = first_url(str(row.get("homepage") or ""))
            item["detail_done"] = True
        else:
            status, body = fetch(CULTURE, "detail2", {"seq": item["id"].split("-", 1)[1]})
            rows = xml_items(body)
            if not rows:
                if "<resultCode>00" not in body:
                    log.append(f"문화정보 상세 실패 {item['id']}: {status} {body[:120]}")
                    continue
                rows = [{}]
            row = rows[0]
            item["url"] = first_url(row.get("url", ""))
            item["price"] = row.get("price", "")[:80]
            item["tel"] = row.get("phone", "")[:40]
            item["addr"] = row.get("placeAddr", "")[:120]
            item["detail_done"] = True
        time.sleep(0.15)
    return calls


def main() -> int:
    log: List[str] = []
    old: Dict[str, Dict[str, Any]] = {}
    if OUT.exists():
        try:
            old = {row["id"]: row for row in json.loads(OUT.read_text(encoding="utf-8")).get("items", [])}
        except Exception:  # noqa: BLE001
            old = {}
    festivals = collect_festivals(log)
    culture = collect_culture(log)
    if not festivals and not culture:
        print(json.dumps({"saved": False, "reason": "받은 자료가 없어 기존 파일을 그대로 둡니다", "log": log[:10]}, ensure_ascii=False))
        return 1
    if not festivals:
        festivals = [row for row in old.values() if row.get("src") == "tour" and row.get("end", "") >= TODAY.isoformat()]
        log.append("축제 목록을 받지 못해 지난 자료를 유지")
    if not culture:
        culture = [row for row in old.values() if row.get("src") == "culture" and row.get("end", "") >= TODAY.isoformat()]
        log.append("문화정보 목록을 받지 못해 지난 자료를 유지")
    items = sorted(festivals + culture, key=lambda row: (row["sido"], row["end"], row["title"]))
    calls = add_details(items, old, log)
    OUT.write_text(json.dumps({
        "fetched_at": NOW.isoformat(timespec="seconds"),
        "source": "한국관광공사 국문 관광정보 서비스, 한국문화정보원 한눈에보는문화정보",
        "items": items,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    by_sido: Dict[str, int] = {}
    for row in items:
        by_sido[row["sido"]] = by_sido.get(row["sido"], 0) + 1
    print(json.dumps({
        "saved": True, "festivals": len(festivals), "culture": len(culture), "detail_calls": calls,
        "with_url": sum(1 for row in items if row.get("url")), "detail_pending": sum(1 for row in items if not row.get("detail_done")),
        "by_sido": by_sido, "log": log[:10],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
