#!/usr/bin/env python3
"""오늘 SNS에 올릴 내용을 사이트 자료에서 골라 data/sns_today.json 으로 쓴다.

사용: python3 tools/sns_pick.py morning|evening|reel [--date YYYY-MM-DD] [--commit]
- morning: 요일별 카드(인스타그램 + 스레드)
- evening: 스레드 짧은 글 한 편(오늘의 한 곳)
- reel: 짧은 영상(인스타그램 릴스 + 유튜브 쇼츠). 아침 카드와 다른 요일 주제를 쓰고 data/sns_reel_today.json 에 쓴다.
--commit 을 주면 올린 것으로 보고 data/sns_log.json 에 기록한다(게시가 끝난 뒤에만 쓴다).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pages as bp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "data" / "sns_log.json"
OUT = ROOT / "data" / "sns_today.json"
SITE = "https://uribinjari.kr"
SIDO_ROTATION = ["경기", "부산", "강원", "인천", "경남", "대구", "충남", "전북", "경북", "대전", "충북", "전남광주", "울산", "제주", "세종", "서울"]
TAGS = "#아이랑갈만한곳 #주말나들이 #어린이체험 #육아정보 #아이와함께"
CLOSING = "접수 상태와 일정은 바뀔 수 있어요. 지금 신청되는지, 우리 동네엔 뭐가 있는지는 프로필 링크(uribinjari.kr)에서 확인하세요."


def clean(title: str, limit: int = 22) -> str:
    text = re.sub(r"^(\s*(\[[^\]]*\]|\([^)]*\)))+\s*", "", str(title or "")).strip()
    text = re.sub(r"\s+", " ", text)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def week_label(day: dt.date) -> str:
    return f"{day.month}월 {day.day}일 기준"


KID_PLACE_WORDS = ("어린이", "키즈", "과학", "동물", "아쿠아", "수족관", "공룡", "곤충", "천문", "놀이", "체험", "생태", "목장", "식물원", "수목원", "썰매", "자연사")
PLACE_BADGE = {"museum": "박물관·전시", "nature": "동물·자연", "play": "놀이", "make": "체험"}


def kid_first(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(rows, key=lambda r: (not any(w in str(r.get("title")) for w in KID_PLACE_WORDS), str(r.get("title"))))


def load_log() -> List[Dict[str, Any]]:
    try:
        return json.loads(LOG.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []


def recent_ids(log: List[Dict[str, Any]], day: dt.date, days: int = 14) -> set:
    since = (day - dt.timedelta(days=days)).isoformat()
    return {i for row in log if row.get("date", "") >= since for i in row.get("ids", [])}


def seoul_row(item: Dict[str, Any], mode: str) -> Dict[str, Any]:
    if mode == "soon":
        badge = bp.to_month_day(str(item.get("rcpt_begin", ""))) + " 접수 시작"
    else:
        badge = bp.to_month_day(str(item.get("rcpt_end", ""))) + " 마감"
    meta = " · ".join(p for p in (str(item.get("area") or ""), clean(item.get("place"), 16)) if p)
    return {"id": "seoul-" + str(item.get("svcid")), "badge": badge, "hot": mode != "soon", "free": item.get("pay") == "무료",
            "t": clean(item.get("name")), "m": meta, "line": f"{badge} {clean(item.get('name'), 30)} ({item.get('area')})"}


def event_row(row: Dict[str, Any], today: str) -> Dict[str, Any]:
    started = row.get("start", "") <= today
    badge = f"{bp.md(row['end'])}까지" if started else f"{bp.md(row['start'])} 시작"
    where = " ".join(p for p in (str(row.get("sido") or ""), str(row.get("sigungu") or "")) if p)
    return {"id": row["id"], "badge": badge, "hot": False, "free": str(row.get("price") or "").strip() == "무료",
            "t": clean(row.get("title")), "m": f"{where} · {row.get('kind')}", "line": f"{badge} {clean(row.get('title'), 30)} ({where})"}


def place_row(row: Dict[str, Any]) -> Dict[str, Any]:
    where = " ".join(p for p in (str(row.get("sido") or ""), str(row.get("sigungu") or "")) if p)
    return {"id": row["id"], "badge": PLACE_BADGE.get(row.get("cat"), "갈 곳"), "hot": False, "free": False,
            "t": clean(row.get("title")), "m": where, "line": f"{clean(row.get('title'), 30)} ({where})"}


def main() -> int:
    slot = sys.argv[1] if len(sys.argv) > 1 else "morning"
    day = dt.datetime.now(bp.KST).date()
    if "--date" in sys.argv:
        day = dt.date.fromisoformat(sys.argv[sys.argv.index("--date") + 1])
    global OUT
    if slot == "reel":
        OUT = ROOT / "data" / "sns_reel_today.json"
    log = load_log()
    if "--commit" in sys.argv:
        try:
            plan = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            print(json.dumps({"committed": False, "reason": "sns_today.json 없음"}, ensure_ascii=False))
            return 1
        log.append({"date": plan.get("date"), "slot": plan.get("slot"), "ids": plan.get("ids", [])})
        LOG.write_text(json.dumps(log[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"committed": True, "date": plan.get("date"), "slot": plan.get("slot")}, ensure_ascii=False))
        return 0
    if any(row.get("date") == day.isoformat() and row.get("slot") == slot for row in log):
        print(json.dumps({"skip": True, "reason": f"{day} {slot} 은 이미 올림"}, ensure_ascii=False))
        return 0

    bp.TODAY = day
    today = day.isoformat()
    items = json.loads((ROOT / "data" / "seoul_programs.json").read_text(encoding="utf-8")).get("items", [])
    events = bp.live_events(list(bp.load_optional(ROOT / "data" / "national.json").get("items", [])))
    open_now = [r for r in events if r.get("start", "") <= today]  # "지금 열리는" 제목에는 이미 시작한 행사만
    places = [r for r in bp.load_optional(ROOT / "data" / "places.json").get("items", []) if r.get("sido") in bp.SIDO_SLUGS]
    used = recent_ids(log, day)
    week = day.isocalendar()[1]
    weekday = day.weekday()
    if slot == "reel":
        weekday = (weekday + 3) % 7  # 아침 카드와 겹치지 않게 주제를 사흘 밀어 쓴다

    def fresh(rows: List[Dict[str, Any]], need: int = 4) -> List[Dict[str, Any]]:
        picked = [r for r in rows if r["id"] not in used][:need]
        return picked if len(picked) >= 3 else rows[:need]

    def closing_rows() -> List[Dict[str, Any]]:
        return [seoul_row(i, "closing") for i in bp.closing_soon(items, 12)]

    def event_rows(pool: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [event_row(r, today) for r in pool]

    if slot == "evening":
        pool = [r for r in events if r.get("kid")] + [r for r in places if r.get("img") and any(w in str(r.get("title")) for w in KID_PLACE_WORDS)]
        start = (day.toordinal() * 7) % max(len(pool), 1)
        pool = pool[start:] + pool[:start]
        pick = next((r for r in pool if r["id"] not in used), pool[0] if pool else None)
        if not pick:
            print(json.dumps({"skip": True, "reason": "고를 자료가 없음"}, ensure_ascii=False))
            return 0
        slug = bp.SIDO_SLUGS[pick["sido"]]
        where = " ".join(p for p in (pick["sido"], str(pick.get("sigungu") or "")) if p)
        if pick["id"].startswith("place-"):
            names = dict(bp.PLACE_CATEGORIES)
            detail = names.get(pick.get("cat"), "갈 곳")
            head = "오늘의 한 곳"
        else:
            detail = f"{pick.get('kind')} · {bp.period_text(pick['start'], pick['end'])}"
            head = "지금 열리는 곳" if pick["start"] <= today else "곧 열리는 곳"
        text = (f"{head} · {where}\n\n{pick['title']}\n{detail}\n\n"
                f"{pick['sido']}에서 아이랑 갈 곳 더 보기\n{SITE}/{slug}/")
        plan = {"date": today, "slot": slot, "ids": [pick["id"]], "card": None,
                "threads": {"text": text[:480], "topicTag": "아이랑갈만한곳"}, "instagram": None}
    else:
        sido = SIDO_ROTATION[week % len(SIDO_ROTATION)]
        link = SITE + "/"
        if weekday == 0:
            kicker, title, rows = f"{week_label(day)} · 서울", "곧 마감되는<br>아이랑 체험", fresh(closing_rows())
            foot, link = "서울시 예약 자료 기준<br>접수 상태는 사이트에서 확인하세요", SITE + "/seoul/"
        elif weekday == 1:
            pool = event_rows([r for r in events if r["sido"] == sido]) + [place_row(r) for r in kid_first([x for x in places if x["sido"] == sido and x.get("img") and x.get("cat") in ("play", "nature", "museum")])]
            kicker, title, rows = f"{week_label(day)} · 지역 소개", f"{sido}에서<br>아이랑 갈 곳", fresh(pool)
            foot, link = "일정과 운영 시간은 바뀔 수 있어요<br>가기 전 안내를 확인하세요", f"{SITE}/{bp.SIDO_SLUGS[sido]}/"
        elif weekday == 2:
            pool = [seoul_row(i, "closing") for i in bp.closing_soon([x for x in items if x.get("pay") == "무료"], 12)]
            kicker, title, rows = f"{week_label(day)} · 서울", "지금 신청되는<br>무료 체험", fresh(pool)
            foot, link = "서울시 예약 자료 기준<br>접수 상태는 사이트에서 확인하세요", SITE + "/free/"
        elif weekday == 3:
            sat = day + dt.timedelta(days=(5 - day.weekday()) % 7)
            sun = sat + dt.timedelta(days=1)
            pool = [r for r in events if r["start"] <= sun.isoformat() and r["end"] >= sat.isoformat()]
            kicker, title, rows = f"{sat.month}월 {sat.day}일~{sun.day}일 · 전국", "이번 주말<br>아이랑 갈 곳", fresh(event_rows(pool))
            foot = "일정은 바뀔 수 있어요<br>가기 전 주최 측 안내를 확인하세요"
        elif weekday == 4:
            kicker, title, rows = f"{week_label(day)} · 전국", "지금 열리는<br>축제·공연", fresh(event_rows(open_now))
            foot = "일정은 바뀔 수 있어요<br>가기 전 주최 측 안내를 확인하세요"
        elif weekday == 5:
            sido = SIDO_ROTATION[(week + 5) % len(SIDO_ROTATION)]
            pool = [place_row(r) for r in kid_first([x for x in places if x["sido"] == sido and x.get("img") and x.get("cat") == "museum"])]
            kicker, title, rows = f"{week_label(day)} · 실내 나들이", f"{sido} 박물관·<br>과학관·미술관", fresh(pool)
            foot, link = "운영 시간과 휴관일은<br>가기 전에 확인하세요", f"{SITE}/{bp.SIDO_SLUGS[sido]}/"
        else:
            pool = [seoul_row(i, "soon") for i in bp.opening_soon(items, 12)]
            kicker, title, rows = f"{week_label(day)} · 서울", "곧 접수가<br>열리는 체험", fresh(pool)
            foot, link = "서울시 예약 자료 기준<br>접수 시작 시각은 공식 예약처에서 확인하세요", SITE + "/seoul/"
        if len(rows) < 3:
            kicker, title, rows = f"{week_label(day)} · 전국", "지금 열리는<br>축제·공연", fresh(event_rows(open_now))
            foot, link = "일정은 바뀔 수 있어요<br>가기 전 주최 측 안내를 확인하세요", SITE + "/"
        if len(rows) < 3:
            print(json.dumps({"skip": True, "reason": "카드에 넣을 자료가 3건 미만"}, ensure_ascii=False))
            return 0
        plain = title.replace("<br>", " ")
        bullets = "\n".join("· " + r["line"] for r in rows)
        caption = f"{plain} {len(rows)}곳\n({kicker})\n\n{bullets}\n\n{CLOSING}\n\n{TAGS}"
        threads = f"{plain} {len(rows)}곳 ({kicker})\n\n{bullets}\n\n접수 상태와 일정은 바뀔 수 있어요. 지금 정보는 여기서 확인하세요.\n{link}"
        if len(threads) > 490:
            threads = f"{plain} {len(rows)}곳을 카드로 모았어요. ({kicker})\n\n접수 상태와 일정은 바뀔 수 있어요. 지금 정보는 여기서 확인하세요.\n{link}"
        plan = {
            "date": today, "slot": slot, "ids": [r["id"] for r in rows],
            "card": {"file": f"{day.strftime('%Y%m%d')}-{slot}.jpg", "kicker": kicker, "title": f"{title} {len(rows)}곳",
                     "rows": [{k: r[k] for k in ("badge", "hot", "free", "t", "m")} for r in rows], "foot": foot},
            "instagram": {"text": caption},
            "threads": {"text": threads, "topicTag": "아이랑갈만한곳"},
        }
        if slot == "reel":
            plan["card"]["file"] = f"{day.strftime('%Y%m%d')}-reel.mp4"
            plan["card"]["foot"] = ""
            plan["threads"] = None
            plan["youtube"] = {
                "title": f"{plain} {len(rows)}곳 | 아이랑 갈 곳 ({day.month}월 {day.day}일 기준) #shorts"[:100],
                "text": f"{plain} {len(rows)}곳 ({kicker})\n\n{bullets}\n\n접수 상태와 일정은 바뀔 수 있어요. 지금 정보는 {SITE} 에서 지역별로 확인하세요.\n\n{TAGS}",
                "tags": ["아이랑갈만한곳", "주말나들이", "어린이체험", "육아정보", "아이와함께"],
            }
    OUT.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(plan, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
