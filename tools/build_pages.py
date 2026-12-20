#!/usr/bin/env python3
"""우리 동네 빈자리: 자료 파일로 공개 페이지를 만든다.

읽는 자료
- data/seoul_programs.json : 서울시 공공서비스예약(접수 상태 있음)
- data/national.json       : 전국 축제·행사, 어린이 공연·전시 (없어도 된다)
- data/places.json         : 전국 상시 갈 곳 (없어도 된다)

만드는 것
- docs/<시도>/ (서울 seoul, 경기 gyeonggi …), docs/<서울 구>/, docs/kidscafe/, docs/free/
- docs/index.html 의 표시 사이(지역메뉴, 서울데이터), docs/search.json, docs/sitemap.xml
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
BASE_URL = "https://uribinjari.kr"
SOURCE_NOTE = (
    "예약 상태는 서울시 공공서비스예약 데이터 기준이며 연계 시간 차이가 있을 수 있습니다. "
    "실제 잔여석과 접수 가능 여부는 공식 예약처에서 확인하세요. "
    "이 사이트는 예약이나 결제를 받지 않습니다."
)
SOURCE_CREDIT = "자료: 서울시 공공서비스예약(서울 열린데이터광장, 공공누리 제1유형)"
NATIONAL_NOTE = (
    "축제·공연 일정과 장소 정보는 바뀔 수 있으니 가기 전에 주최 측 안내를 확인하세요. "
    "자료·사진: 한국관광공사 국문 관광정보 서비스, 한국문화정보원 문화포털"
)
MARKER_START = "<!-- 서울데이터 시작 -->"
MARKER_END = "<!-- 서울데이터 끝 -->"
NAV_START = "<!-- 지역메뉴 시작 -->"
NAV_END = "<!-- 지역메뉴 끝 -->"
FACTS_START = "<!-- 현황 시작 -->"
FACTS_END = "<!-- 현황 끝 -->"
GA_START = "<!-- 측정 시작 -->"
GA_END = "<!-- 측정 끝 -->"


def analytics_snippet(root: Path) -> str:
    """data/site_config.json 의 ga_id(G-로 시작하는 구글 애널리틱스 측정 ID)가 있으면 측정 코드를 넣는다."""
    try:
        ga_id = str(json.loads((root / "data" / "site_config.json").read_text(encoding="utf-8")).get("ga_id") or "")
    except Exception:  # noqa: BLE001
        ga_id = ""
    script = "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());"
    if re.fullmatch(r"GTM-[A-Z0-9]{6,14}", ga_id):
        # 구글이 안내한 'Google 태그 직접 설치' 코드 그대로(컨테이너 ID 방식)
        return f'<script async src="https://www.googletagmanager.com/gtm.js?id={ga_id}"></script>\n' + script + "</script>"
    if re.fullmatch(r"G-[A-Z0-9]{6,14}", ga_id):
        return f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>\n' + script + f"gtag('config','{ga_id}');</script>"
    return ""


ANALYTICS = ""

STATUS_LABEL = {"접수중": "접수중", "안내중": "접수 예정", "예약마감": "마감"}
STATUS_ORDER = {"접수중": 0, "접수 예정": 1, "안내중": 2, "마감": 3}

DISTRICT_SLUGS = {
    "강남구": "gangnam", "강동구": "gangdong", "강북구": "gangbuk", "강서구": "gangseo", "관악구": "gwanak",
    "광진구": "gwangjin", "구로구": "guro", "금천구": "geumcheon", "노원구": "nowon", "도봉구": "dobong",
    "동대문구": "dongdaemun", "동작구": "dongjak", "마포구": "mapo", "서대문구": "seodaemun", "서초구": "seocho",
    "성동구": "seongdong", "성북구": "seongbuk", "송파구": "songpa", "양천구": "yangcheon",
    "영등포구": "yeongdeungpo", "용산구": "yongsan", "은평구": "eunpyeong", "종로구": "jongno", "중구": "junggu",
    "중랑구": "jungnang", "서울 전체": "seoul-all",
}
DISTRICT_ORDER = sorted(DISTRICT_SLUGS.keys(), key=lambda name: (name == "서울 전체", name))

SIDO_SLUGS = {
    "서울": "seoul", "경기": "gyeonggi", "인천": "incheon", "부산": "busan", "대구": "daegu",
    "대전": "daejeon", "울산": "ulsan", "세종": "sejong", "강원": "gangwon", "충북": "chungbuk", "충남": "chungnam",
    "전북": "jeonbuk", "전남광주": "jeonnam-gwangju", "경북": "gyeongbuk", "경남": "gyeongnam", "제주": "jeju",
}

CATEGORY_BY_MINCLASS = {"전시/관람": "museum", "역사": "museum", "자연/과학": "nature", "공원탐방": "park", "산림여가": "park"}
PLACE_CATEGORIES = (
    ("museum", "박물관·과학관·미술관"),
    ("nature", "동물·자연"),
    ("play", "놀이·테마파크"),
    ("make", "체험"),
)
PAGE_LIMIT = 24

ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></symbol>
<symbol id="i-museum" viewBox="0 0 24 24"><path d="M3 9l9-5 9 5M5 10v8M10 10v8M14 10v8M19 10v8M3 20h18"/></symbol>
<symbol id="i-nature" viewBox="0 0 24 24"><path d="M12 21v-8M12 13c-4 0-6-3-6-7 4 0 6 3 6 7zM12 13c4 0 6-3 6-7-4 0-6 3-6 7z"/></symbol>
<symbol id="i-park" viewBox="0 0 24 24"><path d="M12 3l6 9H6l6-9zM12 9l7 10H5l7-10zM12 19v2"/></symbol>
<symbol id="i-make" viewBox="0 0 24 24"><path d="M4 20l4-1L19 8l-3-3L5 16l-1 4zM14 7l3 3"/></symbol>
<symbol id="i-kids" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M9 14c1 1.3 5 1.3 6 0M9 10h.01M15 10h.01"/></symbol>
<symbol id="i-free" viewBox="0 0 24 24"><path d="M4 11h16v9H4zM3 7h18v4H3zM12 7v13M12 7c-1.5-4-6-3-4 0M12 7c1.5-4 6-3 4 0"/></symbol>
<symbol id="i-event" viewBox="0 0 24 24"><path d="M4 20l5-13 8 8-13 5zM14 6l1-3M18 10l3-1M17 5l2-2"/></symbol>
<symbol id="i-play" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17M3.5 12h17M6 6l12 12M18 6L6 18"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s7-6.2 7-11.5A7 7 0 005 9.500C5 14.800 12 21 12 21z"/><circle cx="12" cy="9.500" r="2.500"/></symbol>
</defs></svg>"""


# ---------- 작은 도구 ----------

def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def icon(name: str) -> str:
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-{name}"/></svg>'


def parse_dt(value: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.strptime(value.strip(), "%Y-%m-%d %H:%M:%S.%f")
    except ValueError:
        return None


def to_month_day(value: str) -> str:
    parsed = parse_dt(value)
    return f"{parsed.month}월 {parsed.day}일" if parsed else ""


def to_month_day_range(begin: str, end: str) -> str:
    begin_text, end_text = to_month_day(begin), to_month_day(end)
    if begin_text and end_text:
        return f"{begin_text}~{end_text}"
    return begin_text or end_text


def date_only(value: str) -> str:
    parsed = parse_dt(value)
    return parsed.date().isoformat() if parsed else ""


def md(iso: str) -> str:
    try:
        day = dt.date.fromisoformat(iso)
    except ValueError:
        return ""
    return f"{day.month}월 {day.day}일"


def period_text(start: str, end: str) -> str:
    if start == end:
        return md(start)
    return f"{md(start)}~{md(end)}"


def format_fetched_line(fetched_at: str) -> tuple[str, str]:
    parsed = dt.datetime.fromisoformat(fetched_at)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=KST)
    local = parsed.astimezone(KST)
    return f"{local.year}년 {local.month}월 {local.day}일 {local.hour:02d}:{local.minute:02d}", local.date().isoformat()


def load_optional(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"items": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"items": []}


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------- 서울 예약 자료 ----------

def map_status(raw_status: str) -> str:
    return STATUS_LABEL.get(raw_status, raw_status or "안내")


def status_of(item: Dict[str, Any]) -> str:
    """접수 시작일이 아직 오지 않은 '안내중'만 '접수 예정'으로 부른다."""
    label = map_status(str(item.get("status", "")))
    if label == "접수 예정":
        begin = parse_dt(str(item.get("rcpt_begin", "")))
        if not begin or begin.date() <= TODAY:
            return "안내중"
    return label


def is_kidscafe(item: Dict[str, Any]) -> bool:
    return "키즈카페" in str(item.get("name", ""))


def category_of(item: Dict[str, Any]) -> str:
    if is_kidscafe(item):
        return "kids"
    return CATEGORY_BY_MINCLASS.get(str(item.get("minclass", "")), "make")


def for_families(item: Dict[str, Any]) -> bool:
    text = str(item.get("name", "")) + str(item.get("target", ""))
    return "단체" not in text and "기관" not in text


def rcpt_end_key(item: Dict[str, Any]) -> dt.datetime:
    return parse_dt(str(item.get("rcpt_end", ""))) or dt.datetime.max


def sort_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(items, key=lambda item: (STATUS_ORDER.get(status_of(item), 99), rcpt_end_key(item), str(item.get("name", ""))))


def count_open(items: List[Dict[str, Any]]) -> int:
    return sum(1 for item in items if status_of(item) == "접수중")


def build_card(item: Dict[str, Any]) -> str:
    status = status_of(item)
    closed_class = ' class="closed"' if status == "마감" else ""
    rcpt_range = to_month_day_range(str(item.get("rcpt_begin", "")), str(item.get("rcpt_end", "")))
    open_range = to_month_day_range(str(item.get("open_begin", "")), str(item.get("open_end", "")))
    tel = str(item.get("tel", "") or "").strip()
    time_min = str(item.get("time_min", "") or "").strip()
    time_max = str(item.get("time_max", "") or "").strip()
    details = [
        f"<div><dt>장소</dt><dd>{esc(item.get('place'))}</dd></div>",
        f"<div><dt>대상</dt><dd>{esc(item.get('target'))}</dd></div>",
        f"<div><dt>비용</dt><dd>{esc(item.get('pay'))}</dd></div>",
        f"<div><dt>접수 기간</dt><dd>{esc(rcpt_range)}</dd></div>",
        f"<div><dt>이용 기간</dt><dd>{esc(open_range)}</dd></div>",
    ]
    if not (time_min == "00:00" and time_max == "00:00") and (time_min or time_max):
        details.append(f"<div><dt>시간</dt><dd>{esc(time_min)}~{esc(time_max)}</dd></div>")
    if tel:
        details.append(f"<div><dt>문의</dt><dd>{esc(tel)}</dd></div>")
    return (
        f"<article{closed_class}><p class=\"status\">{esc(status)}</p><h3>{esc(item.get('name'))}</h3>"
        f"<dl>{''.join(details)}</dl>"
        f"<a class=\"official\" href=\"{esc(item.get('url'))}\">공식 예약처에서 확인</a></article>"
    )


def build_cards_block(items: List[Dict[str, Any]]) -> str:
    if not items:
        return "<p>지금 표시할 일정이 없습니다</p>"
    return '<div class="cards">\n' + "\n".join(build_card(item) for item in sort_items(items)) + "\n</div>"


def build_mini_card(item: Dict[str, Any]) -> str:
    status = status_of(item)
    category = category_of(item)
    end = date_only(str(item.get("rcpt_end", "")))
    begin = date_only(str(item.get("rcpt_begin", "")))
    attrs = ""
    badges: List[str] = []
    if status == "접수중" and end:
        attrs = f' data-end="{end}"'
        badges.append(f'<span class="badge due">{esc(to_month_day(str(item.get("rcpt_end", ""))))} 마감</span>')
    elif status == "접수 예정" and begin:
        attrs = f' data-begin="{begin}"'
        badges.append(f'<span class="badge soon">{esc(to_month_day(str(item.get("rcpt_begin", ""))))} 접수 시작</span>')
    else:
        badges.append(f'<span class="badge">{esc(status)}</span>')
    if item.get("pay") == "무료":
        badges.append('<span class="badge free">무료</span>')
    place_line = " · ".join(part for part in (str(item.get("place", "") or ""), str(item.get("area", "") or "")) if part)
    target = str(item.get("target", "") or "")
    target_line = f'<span class="meta">{esc(target)}</span>' if target else ""
    return (
        f'<a class="mini" href="{esc(item.get("url"))}"{attrs}>'
        f'<span class="ico c-{category}">{icon(category)}</span>'
        f'<span class="mini-body"><span class="badges">{"".join(badges)}</span>'
        f'<strong>{esc(item.get("name"))}</strong>'
        f'<span class="meta">{esc(place_line)}</span>{target_line}</span></a>'
    )


def closing_soon(items: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    rows = [
        item for item in items
        if not is_kidscafe(item) and status_of(item) == "접수중" and for_families(item)
        and (parse_dt(str(item.get("rcpt_end", ""))) or dt.datetime.max).date() >= TODAY
    ]
    return sorted(rows, key=lambda item: (rcpt_end_key(item), str(item.get("name", ""))))[:limit]


def opening_soon(items: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    rows = [item for item in items if not is_kidscafe(item) and status_of(item) == "접수 예정" and for_families(item)]
    return sorted(rows, key=lambda item: (parse_dt(str(item.get("rcpt_begin", ""))) or dt.datetime.max, str(item.get("name", ""))))[:limit]


# ---------- 전국 자료 ----------

def live_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    today = TODAY.isoformat()
    rows = [row for row in events if row.get("end", "") >= today and row.get("sido") in SIDO_SLUGS]
    return sorted(rows, key=lambda row: (not row.get("kid"), row.get("start", "") > today, row.get("end", ""), row.get("title", "")))


def event_link(row: Dict[str, Any]) -> str:
    url = str(row.get("url") or "")
    if url.startswith("http"):
        return url
    return "https://search.naver.com/search.naver?query=" + urllib.parse.quote(str(row.get("title", "")))


def place_link(row: Dict[str, Any]) -> str:
    return "https://map.naver.com/p/search/" + urllib.parse.quote(str(row.get("title", "")))


def photo(row: Dict[str, Any], category: str) -> str:
    image = str(row.get("img") or "")
    inner = f'<img src="{esc(image)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if image.startswith("https://") else ""
    return f'<span class="ph c-{category}">{icon(category)}{inner}</span>'


def build_event_card(row: Dict[str, Any]) -> str:
    today = TODAY.isoformat()
    started = row.get("start", "") <= today
    when = f"진행 중 · {md(row['end'])}까지" if started else f"{md(row['start'])} 시작"
    badges = [f'<span class="badge {"due" if started else "soon"}">{esc(when)}</span>', f'<span class="badge">{esc(row.get("kind"))}</span>']
    price = str(row.get("price") or "")
    if price.strip() == "무료":
        badges.append('<span class="badge free">무료</span>')
    where = " · ".join(part for part in (str(row.get("sigungu") or row.get("sido") or ""), str(row.get("place") or "")) if part)
    lines = [f'<span class="meta">{esc(period_text(row["start"], row["end"]))}</span>', f'<span class="meta">{esc(where)}</span>']
    if price and price.strip() != "무료":
        lines.append(f'<span class="meta">{esc(price)}</span>')
    return (
        f'<a class="pic" href="{esc(event_link(row))}" rel="noopener" data-sg="{esc(row.get("sigungu"))}" data-end="{esc(row.get("end"))}">'
        f'{photo(row, "event")}<span class="pic-body"><span class="badges">{"".join(badges)}</span>'
        f'<strong>{esc(row.get("title"))}</strong>{"".join(lines)}</span></a>'
    )


def build_place_card(row: Dict[str, Any]) -> str:
    category = str(row.get("cat") or "make")
    addr = str(row.get("addr") or "")
    tel = str(row.get("tel") or "")
    tel_line = f'<span class="meta">{esc(tel)}</span>' if tel else ""
    return (
        f'<a class="pic" href="{esc(place_link(row))}" rel="noopener" data-sg="{esc(row.get("sigungu"))}">'
        f'{photo(row, category)}<span class="pic-body"><strong>{esc(row.get("title"))}</strong>'
        f'<span class="meta">{esc(addr)}</span>{tel_line}'
        f'<span class="go">{icon("pin")}지도에서 보기</span></span></a>'
    )


def grid(cards: List[str], limit: int = PAGE_LIMIT) -> str:
    more = f'<button type="button" class="more-btn" hidden>더 보기</button>' if len(cards) > limit else ""
    return f'<div class="grid" data-limit="{limit}">' + "\n".join(cards) + f"</div>{more}"


# ---------- 공통 틀 ----------

def build_nav(prefix: str, sido_counts: Dict[str, int], current: str = "") -> str:
    links = []
    for name, slug in SIDO_SLUGS.items():
        count = sido_counts.get(name, 0)
        if not count:
            continue
        here = ' aria-current="page"' if name == current else ""
        links.append(f'<a href="{prefix}{slug}/"{here}><span>{name}</span><b>{count}</b></a>')
    return (
        '<nav class="side" aria-label="지역 고르기">'
        '<p class="side-title">지역 고르기</p>'
        f'<div class="side-links">{"".join(links)}</div>'
        '<p class="side-title">모아 보기</p>'
        f'<div class="side-links"><a href="{prefix}free/"><span>서울 무료 체험</span></a>'
        f'<a href="{prefix}kidscafe/"><span>서울형 키즈카페</span></a>'
        f'<a href="{prefix}#direct"><span>직접 확인한 강서·부천</span></a></div>'
        "</nav>"
    )


def build_page_html(title: str, description: str, canonical_path: str, area_label: str, intro_line: str,
                    stamp_line: str, sections: str, nav: str, footer_note: str, region_name: str = "") -> str:
    region_attr = f' data-region="{esc(region_name)}" data-region-path="{esc(canonical_path)}/"' if region_name else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{BASE_URL}/{canonical_path}/">
<link rel="stylesheet" href="../style.css">
{ANALYTICS}
<script src="../region.js" defer></script>
</head>
<body{region_attr}>
{ICONS}
<header><a class="brand" href="../">우리 동네 빈자리</a><a class="home-link" href="../#regions">지역 바꾸기</a></header>
<div class="shell">
{nav}
<main>
<section class="hero" aria-labelledby="title">
<p class="area">{esc(area_label)}</p>
<h1 id="title">{esc(title.split(" | ")[0])}</h1>
<p>{esc(intro_line)}</p>
<p class="stamp">{esc(stamp_line)}</p>
</section>
{sections}
<p class="note foot-note">{esc(footer_note)}</p>
</main>
</div>
<footer>우리 동네 빈자리 · 카드를 누르면 공식 안내나 지도로 이동합니다</footer>
</body>
</html>
"""


def section(title: str, body: str, anchor: str = "", lead: str = "") -> str:
    ident = f' id="{anchor}"' if anchor else ""
    lead_html = f'<p class="lead">{lead}</p>' if lead else ""
    return f"<section{ident}><h2>{esc(title)}</h2>{lead_html}{body}</section>"


def national_sections(events: List[Dict[str, Any]], places: List[Dict[str, Any]], with_filter: bool, extra: str = "") -> str:
    parts: List[str] = []
    if with_filter:
        names = sorted({str(row.get("sigungu")) for row in events + places if row.get("sigungu")})
        if len(names) > 1:
            options = "".join(f'<option value="{esc(name)}">{esc(name)}</option>' for name in names)
            parts.append(
                '<section class="filter-bar"><label for="sg">시·군·구 고르기</label>'
                f'<select id="sg"><option value="">전체</option>{options}</select>'
                f'<p class="note" id="sg-count" role="status"></p>{extra}</section>'
            )
    if events:
        parts.append(section("축제·공연·전시", grid([build_event_card(row) for row in events]), "events"))
    for key, label in PLACE_CATEGORIES:
        rows = sorted([row for row in places if row.get("cat") == key], key=lambda row: (not row.get("img"), str(row.get("title"))))
        if rows:
            parts.append(section(label, grid([build_place_card(row) for row in rows]), f"place-{key}", f"{len(rows)}곳"))
    return "\n".join(parts)


# ---------- 첫 화면 ----------

def build_home_block(items: List[Dict[str, Any]], events: List[Dict[str, Any]], sido_counts: Dict[str, int],
                     kidscafe_count: Dict[str, int], free_count: Dict[str, int], fetched_line: str) -> str:
    programs = [item for item in items if not is_kidscafe(item)]
    open_count = sum(1 for item in programs if status_of(item) == "접수중")
    soon_count = sum(1 for item in programs if status_of(item) == "접수 예정")
    closing = closing_soon(items, 6)
    opening = opening_soon(items, 4)
    tiles = "".join(
        f'<a class="region" href="{slug}/"><strong>{name}</strong><span>{sido_counts[name]}곳</span></a>'
        for name, slug in SIDO_SLUGS.items() if sido_counts.get(name)
    )
    parts = [
        MARKER_START,
        '<section id="regions" aria-labelledby="region-title">',
        '<h2 id="region-title">어느 지역이 궁금하세요?</h2>',
        '<p class="lead" id="last-region" hidden></p>',
        f'<div class="regions">{tiles}</div>',
        "</section>",
        '<section id="results-section" aria-live="polite" hidden>',
        '<div class="sec-head"><h2 id="results-title">검색 결과</h2><button type="button" class="clear" id="results-clear">지우기</button></div>',
        '<div class="minis" id="results"></div>',
        '<p class="note" id="results-note"></p>',
        "</section>",
        '<section aria-label="한눈에 보기">',
        '<div class="block stats">',
        f'<button type="button" class="tile main" data-st="접수중" aria-pressed="false"><span>지금 접수중</span><b>{open_count}</b></button>',
        f'<button type="button" class="tile" data-st="접수 예정" aria-pressed="false"><span>곧 열려요</span><b>{soon_count}</b></button>',
        f'<a class="tile" href="free/"><span>무료 체험</span><b>{free_count["total"]}</b></a>',
        "</div>",
        '<div class="block"><h2>뭐 하고 놀까?</h2><div class="cats">',
        f'<button type="button" class="cat c-event" data-cat="event" aria-pressed="false">{icon("event")}축제·공연</button>',
        f'<button type="button" class="cat c-museum" data-cat="museum" aria-pressed="false">{icon("museum")}박물관·전시</button>',
        f'<button type="button" class="cat c-nature" data-cat="nature" aria-pressed="false">{icon("nature")}동물·자연</button>',
        f'<button type="button" class="cat c-play" data-cat="play" aria-pressed="false">{icon("play")}놀이·테마파크</button>',
        f'<button type="button" class="cat c-make" data-cat="make" aria-pressed="false">{icon("make")}체험·만들기</button>',
        f'<a class="cat c-kids" href="kidscafe/">{icon("kids")}키즈카페 {kidscafe_count["total"]}</a>',
        "</div></div>",
        "</section>",
    ]
    top_events = events[:12]
    if top_events:
        parts += [
            '<section aria-labelledby="event-title">',
            '<div class="sec-head"><h2 id="event-title">지금 열리는 축제·공연</h2><span class="note">옆으로 넘겨 보세요</span></div>',
            '<div class="row">' + "\n".join(build_event_card(row) for row in top_events) + "</div>",
            "</section>",
        ]
    parts += [
        '<section aria-labelledby="closing-title">',
        '<h2 id="closing-title">서두르세요, 곧 마감</h2>',
        '<p class="lead">서울 공공 예약 체험 · 마감이 가까운 순</p>',
        ('<div class="minis">' + "\n".join(build_mini_card(item) for item in closing) + "</div>") if closing else "<p>지금 표시할 일정이 없습니다</p>",
        "</section>",
    ]
    if opening:
        parts += [
            '<section aria-labelledby="opening-title">',
            '<h2 id="opening-title">곧 접수가 열려요</h2>',
            '<div class="minis">' + "\n".join(build_mini_card(item) for item in opening) + "</div>",
            "</section>",
        ]
    parts += [
        f'<p class="note foot-note">서울시 예약 데이터 기준: {esc(fetched_line)}. {esc(SOURCE_NOTE)} {esc(SOURCE_CREDIT)}. {esc(NATIONAL_NOTE)}</p>',
        MARKER_END,
    ]
    return "\n".join(parts)


def replace_between(text: str, start: str, end: str, block: str) -> str:
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    if not pattern.search(text):
        raise RuntimeError(f"index.html에서 {start} 표시를 찾지 못했습니다.")
    return pattern.sub(lambda _: block, text)


def build_search_index(path: Path, items: List[Dict[str, Any]], events: List[Dict[str, Any]],
                       places: List[Dict[str, Any]], fetched_at: str) -> None:
    rows: List[Dict[str, Any]] = []
    for item in items:
        rows.append({
            "n": str(item.get("name", "") or ""), "a": "서울 " + str(item.get("area", "") or ""),
            "p": str(item.get("place", "") or ""), "t": str(item.get("target", "") or ""),
            "pay": str(item.get("pay", "") or ""), "s": status_of(item), "c": category_of(item),
            "u": str(item.get("url", "") or ""), "e": date_only(str(item.get("rcpt_end", ""))),
            "b": date_only(str(item.get("rcpt_begin", ""))),
        })
    for row in events:
        rows.append({
            "n": str(row.get("title")), "a": " ".join(part for part in (str(row.get("sido") or ""), str(row.get("sigungu") or "")) if part),
            "p": str(row.get("place") or ""), "t": "", "pay": "무료" if str(row.get("price") or "").strip() == "무료" else "",
            "s": "", "c": "event", "g": str(row.get("kind") or "축제·행사"), "u": event_link(row),
            "e": str(row.get("end") or ""), "d": period_text(str(row.get("start")), str(row.get("end"))),
        })
    for row in places:
        rows.append({
            "n": str(row.get("title")), "a": " ".join(part for part in (str(row.get("sido") or ""), str(row.get("sigungu") or "")) if part),
            "p": "", "t": "", "pay": "", "s": "", "c": str(row.get("cat") or "make"), "g": "갈 곳", "u": place_link(row),
        })
    path.write_text(json.dumps({"fetched_at": fetched_at, "items": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build_sitemap(sitemap_path: Path, lastmod_date: str, page_paths: List[str]) -> None:
    urls = [f"{BASE_URL}/"] + [f"{BASE_URL}/{path}/" for path in page_paths]
    body = "\n".join(f"<url><loc>{url}</loc><lastmod>{lastmod_date}</lastmod></url>" for url in urls)
    sitemap_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n",
        encoding="utf-8",
    )


# ---------- 실행 ----------

def main() -> int:
    root = Path(__file__).resolve().parents[1]
    docs = root / "docs"
    global ANALYTICS
    ANALYTICS = analytics_snippet(root)
    payload = json.loads((root / "data" / "seoul_programs.json").read_text(encoding="utf-8"))
    fetched_at = str(payload.get("fetched_at", ""))
    fetched_line, lastmod_date = format_fetched_line(fetched_at)
    items = list(payload.get("items", []))
    events = live_events(list(load_optional(root / "data" / "national.json").get("items", [])))
    places = [row for row in load_optional(root / "data" / "places.json").get("items", []) if row.get("sido") in SIDO_SLUGS]

    by_area: Dict[str, List[Dict[str, Any]]] = {name: [] for name in DISTRICT_SLUGS}
    for item in items:
        area = str(item.get("area", ""))
        if area in by_area:
            by_area[area].append(item)

    sido_counts: Dict[str, int] = {}
    for row in events + places:
        sido_counts[row["sido"]] = sido_counts.get(row["sido"], 0) + 1
    sido_counts["서울"] = sido_counts.get("서울", 0) + len(items)

    seoul_stamp = f"서울시 예약 데이터 기준: {fetched_line}"
    generated_paths: List[str] = []
    district_counts: Dict[str, Dict[str, int]] = {}

    # 서울 구별
    for area, slug in DISTRICT_SLUGS.items():
        district_items = [item for item in by_area[area] if not is_kidscafe(item)]
        target_file = docs / slug / "index.html"
        area_events = [row for row in events if row["sido"] == "서울" and row.get("sigungu") == area]
        area_places = [row for row in places if row["sido"] == "서울" and row.get("sigungu") == area]
        if not district_items and not area_events and not area_places and not target_file.exists():
            continue
        kidscafe_here = sum(1 for item in by_area[area] if is_kidscafe(item))
        body = build_cards_block(district_items)
        if kidscafe_here:
            body += f'<p><a href="../kidscafe/#{slug}">서울형 키즈카페 {kidscafe_here}곳 보기</a></p>'
        sections = section("예약 체험", body, "reserve", "접수중인 것부터 보여드려요")
        sections += "\n" + national_sections(area_events, area_places, with_filter=False)
        label = f"서울 {area}" if area != "서울 전체" else "서울 전체"
        html_text = build_page_html(
            f"{area} 아이랑 갈 곳·체험 예약 | 우리 동네 빈자리",
            f"{area} 어린이 체험 예약 상태와 축제·공연, 박물관·체험장 같은 갈 곳을 한 페이지에 모았습니다.",
            slug, label, f"{area}에서 아이와 할 수 있는 것을 모았어요.", seoul_stamp, sections,
            build_nav("../", sido_counts, "서울"), f"{SOURCE_NOTE} {SOURCE_CREDIT}. {NATIONAL_NOTE}",
            region_name=label,
        )
        write_text(target_file, html_text)
        generated_paths.append(slug)
        if district_items:
            district_counts[area] = {"total": len(district_items), "open": count_open(district_items)}

    # 시·도별
    for name, slug in SIDO_SLUGS.items():
        sido_events = [row for row in events if row["sido"] == name]
        sido_places = [row for row in places if row["sido"] == name]
        if not sido_counts.get(name):
            continue
        sections = ""
        if name == "서울":
            chips = "".join(
                f'<a class="chip" href="../{DISTRICT_SLUGS[area]}/">{area} {district_counts[area]["total"]}</a>'
                for area in DISTRICT_ORDER if area in district_counts
            )
            closing = closing_soon(items, 6)
            body = f'<div class="chips">{chips}</div>'
            if closing:
                body += '<h3 class="sub">곧 마감되는 체험</h3><div class="minis">' + "\n".join(build_mini_card(item) for item in closing) + "</div>"
            body += '<p><a href="../free/">무료 체험 모음</a> · <a href="../kidscafe/">서울형 키즈카페</a></p>'
            sections += section("구별 예약 체험", body, "reserve", "구를 누르면 접수 상태까지 볼 수 있어요") + "\n"
        extra = '<a class="chip" href="../#direct">부천 직접 확인한 체험 보기</a>' if name == "경기" else ""
        sections += national_sections(sido_events, sido_places, with_filter=True, extra=extra)
        stamp = seoul_stamp if name == "서울" else "축제·공연은 하루 3번, 갈 곳은 하루 한 번 새로 받아요"
        html_text = build_page_html(
            f"{name} 아이랑 갈 곳 | 우리 동네 빈자리",
            f"{name}에서 아이와 갈 수 있는 축제·공연과 박물관·과학관·동물원·체험장을 지역별로 모았습니다.",
            slug, f"전국 · {name}", f"축제·공연 {len(sido_events)}개, 갈 곳 {len(sido_places)}곳을 모았어요.", stamp, sections,
            build_nav("../", sido_counts, name),
            (f"{SOURCE_NOTE} {SOURCE_CREDIT}. " if name == "서울" else "") + NATIONAL_NOTE, region_name=name,
        )
        write_text(docs / slug / "index.html", html_text)
        generated_paths.append(slug)

    # 서울형 키즈카페, 무료
    def grouped_page(slug: str, title: str, description: str, intro: str, picker) -> Dict[str, int]:
        groups = {area: sort_items([item for item in by_area[area] if picker(item)]) for area in DISTRICT_ORDER}
        groups = {area: rows for area, rows in groups.items() if rows}
        body = "\n".join(f'<h3 id="{DISTRICT_SLUGS[area]}">{area}</h3>\n{build_cards_block(rows)}' for area, rows in groups.items())
        flat = [item for rows in groups.values() for item in rows]
        write_text(docs / slug / "index.html", build_page_html(
            title, description, slug, "서울 전체", intro, seoul_stamp,
            section("예약 목록", body or "<p>지금 표시할 일정이 없습니다</p>"),
            build_nav("../", sido_counts, "서울"), f"{SOURCE_NOTE} {SOURCE_CREDIT}",
        ))
        generated_paths.append(slug)
        return {"total": len(flat), "open": count_open(flat)}

    kidscafe_count = grouped_page(
        "kidscafe", "서울형 키즈카페 구별 예약 | 우리 동네 빈자리",
        "서울형 키즈카페 예약 상태를 서울시 공공서비스예약 데이터 기준으로 구별 정리했습니다.",
        "서울형 키즈카페 예약 링크를 구별로 모았습니다.", is_kidscafe)
    free_count = grouped_page(
        "free", "서울 무료 어린이 체험 구별 모음 | 우리 동네 빈자리",
        "서울 무료 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 구별 정리했습니다.",
        "무료로 참여 가능한 서울 어린이 체험을 구별로 모았습니다.",
        lambda item: not is_kidscafe(item) and item.get("pay") == "무료")

    # 첫 화면
    index_path = docs / "index.html"
    text = index_path.read_text(encoding="utf-8")
    now = dt.datetime.now(KST)
    open_now = sum(1 for item in items if not is_kidscafe(item) and status_of(item) == "접수중")
    facts = (
        f'<ul class="facts"><li>전국 <b>{sum(sido_counts.values()):,}</b>곳</li>'
        f'<li>서울 접수중 <b>{open_now}</b>개</li>'
        f'<li>{now.month}월 {now.day}일 {now.hour:02d}:{now.minute:02d} 업데이트</li></ul>'
    )
    text = replace_between(text, FACTS_START, FACTS_END, FACTS_START + "\n" + facts + "\n" + FACTS_END)
    text = replace_between(text, GA_START, GA_END, GA_START + "\n" + ANALYTICS + "\n" + GA_END)
    text = replace_between(text, NAV_START, NAV_END, NAV_START + "\n" + build_nav("", sido_counts) + "\n" + NAV_END)
    text = replace_between(text, MARKER_START, MARKER_END, build_home_block(items, events, sido_counts, kidscafe_count, free_count, fetched_line))
    index_path.write_text(text, encoding="utf-8")

    build_search_index(docs / "search.json", items, events, places, fetched_at)
    build_sitemap(docs / "sitemap.xml", max(lastmod_date, TODAY.isoformat()), generated_paths)
    print(json.dumps({
        "pages": len(generated_paths), "seoul_programs": len(items), "events": len(events), "places": len(places),
        "sido": {name: sido_counts[name] for name in SIDO_SLUGS if sido_counts.get(name)},
        "kidscafe": kidscafe_count, "free": free_count,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
