#!/usr/bin/env python3
"""공공데이터포털 인증키가 되는지, 어떤 자료가 오는지 살펴보는 점검용. 키는 출력하지 않는다."""
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = (ROOT / "config" / "datagokr_api_key.txt").read_text(encoding="utf-8").strip()
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y%m%d")


def call(base, op, params):
    query = {"serviceKey": KEY, **params}
    url = f"{base}/{op}?" + urllib.parse.urlencode(query)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "uribinjari-probe"})
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, res.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        body = ""
        if hasattr(exc, "read"):
            try:
                body = exc.read().decode("utf-8", "replace")
            except Exception:  # noqa: BLE001
                pass
        return getattr(exc, "code", type(exc).__name__), body or str(exc)


def show(label, status, body, limit=700):
    print(f"== {label} -> {status}")
    print(body.replace(KEY, "<KEY>")[:limit].replace("\n", " "))
    print()


TOUR = "https://apis.data.go.kr/B551011/KorService2"
COMMON = {"MobileOS": "ETC", "MobileApp": "uribinjari", "_type": "json", "numOfRows": "5", "pageNo": "1"}

status, body = call(TOUR, "searchFestival2", {**COMMON, "eventStartDate": TODAY, "arrange": "A"})
show("관광공사 행사정보(오늘 이후)", status, body, 1500)
for word in ("어린이", "키즈", "체험", "가족"):
    status, body = call(TOUR, "searchKeyword2", {**COMMON, "keyword": word, "numOfRows": "3"})
    try:
        payload = json.loads(body)["response"]["body"]
        items = payload.get("items") or {}
        titles = [i.get("title") for i in (items.get("item") or [])] if isinstance(items, dict) else []
        print(f"== 관광공사 키워드 '{word}' -> {status} totalCount={payload.get('totalCount')} 예: {titles}")
    except Exception:  # noqa: BLE001
        show(f"관광공사 키워드 '{word}'", status, body)
print()

CULTURE = "https://apis.data.go.kr/B553457/cultureinfo"
start = TODAY
end = (dt.datetime.strptime(TODAY, "%Y%m%d") + dt.timedelta(days=30)).strftime("%Y%m%d")
for op in ("period2", "period", "area2", "area", "realm2", "livelihood2"):
    status, body = call(CULTURE, op, {"PageNo": "1", "numOfrows": "3", "from": start, "to": end, "keyword": "어린이"})
    show(f"문화정보 {op}", status, body, 1200)
sys.exit(0)
