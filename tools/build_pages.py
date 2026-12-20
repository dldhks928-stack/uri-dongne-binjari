#!/usr/bin/env python3
"""Build Seoul data driven pages from data/seoul_programs.json."""

from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List

KST = dt.timezone(dt.timedelta(hours=9))
BASE_URL = "https://uribinjari.kr"
SOURCE_NOTE = (
    "상태는 서울시 공공서비스예약 데이터 기준이며 연계 시간 차이가 있을 수 있습니다. "
    "실제 잔여석과 접수 가능 여부는 공식 예약처에서 확인하세요. "
    "이 사이트는 예약이나 결제를 받지 않습니다."
)
SOURCE_CREDIT = "자료: 서울시 공공서비스예약(서울 열린데이터광장, 공공누리 제1유형)"
MARKER_START = "<!-- 서울데이터 시작 -->"
MARKER_END = "<!-- 서울데이터 끝 -->"

STATUS_LABEL = {
    "접수중": "접수중",
    "안내중": "접수 예정",
    "예약마감": "마감",
}
STATUS_ORDER = {"접수중": 0, "접수 예정": 1, "안내중": 2, "마감": 3}
TODAY = dt.datetime.now(KST).date()

DISTRICT_SLUGS = {
    "강남구": "gangnam",
    "강동구": "gangdong",
    "강북구": "gangbuk",
    "강서구": "gangseo",
    "관악구": "gwanak",
    "광진구": "gwangjin",
    "구로구": "guro",
    "금천구": "geumcheon",
    "노원구": "nowon",
    "도봉구": "dobong",
    "동대문구": "dongdaemun",
    "동작구": "dongjak",
    "마포구": "mapo",
    "서대문구": "seodaemun",
    "서초구": "seocho",
    "성동구": "seongdong",
    "성북구": "seongbuk",
    "송파구": "songpa",
    "양천구": "yangcheon",
    "영등포구": "yeongdeungpo",
    "용산구": "yongsan",
    "은평구": "eunpyeong",
    "종로구": "jongno",
    "중구": "junggu",
    "중랑구": "jungnang",
    "서울 전체": "seoul-all",
}

DISTRICT_ORDER = sorted(DISTRICT_SLUGS.keys(), key=lambda name: (name == "서울 전체", name))


def parse_dt(value: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.strptime(value.strip(), "%Y-%m-%d %H:%M:%S.%f")
    except ValueError:
        return None


def to_month_day(value: str) -> str:
    parsed = parse_dt(value)
    if not parsed:
        return ""
    return f"{parsed.month}월 {parsed.day}일"


def to_month_day_range(begin: str, end: str) -> str:
    begin_text = to_month_day(begin)
    end_text = to_month_day(end)
    if begin_text and end_text:
        return f"{begin_text}~{end_text}"
    return begin_text or end_text


def format_fetched_line(fetched_at: str) -> tuple[str, str]:
    parsed = dt.datetime.fromisoformat(fetched_at)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=KST)
    local = parsed.astimezone(KST)
    display = f"{local.year}년 {local.month}월 {local.day}일 {local.hour:02d}:{local.minute:02d}"
    return display, local.date().isoformat()


def escape_text(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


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


def rcpt_end_key(item: Dict[str, Any]) -> dt.datetime:
    parsed = parse_dt(str(item.get("rcpt_end", "")))
    if parsed:
        return parsed
    return dt.datetime.max


def sort_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(
        items,
        key=lambda item: (
            STATUS_ORDER.get(status_of(item), 99),
            rcpt_end_key(item),
            str(item.get("name", "")),
        ),
    )


def build_card(item: Dict[str, Any]) -> str:
    status = status_of(item)
    closed_class = ' class="closed"' if status == "마감" else ""
    name = escape_text(item.get("name", ""))
    place = escape_text(item.get("place", ""))
    target = escape_text(item.get("target", ""))
    pay = escape_text(item.get("pay", ""))
    rcpt_range = escape_text(to_month_day_range(str(item.get("rcpt_begin", "")), str(item.get("rcpt_end", ""))))
    open_range = escape_text(to_month_day_range(str(item.get("open_begin", "")), str(item.get("open_end", ""))))
    tel = str(item.get("tel", "") or "").strip()
    time_min = str(item.get("time_min", "") or "").strip()
    time_max = str(item.get("time_max", "") or "").strip()
    url = escape_text(item.get("url", ""))

    details: List[str] = [
        f"<div><dt>장소</dt><dd>{place}</dd></div>",
        f"<div><dt>대상</dt><dd>{target}</dd></div>",
        f"<div><dt>비용</dt><dd>{pay}</dd></div>",
        f"<div><dt>접수 기간</dt><dd>{rcpt_range}</dd></div>",
        f"<div><dt>이용 기간</dt><dd>{open_range}</dd></div>",
    ]

    if not (time_min == "00:00" and time_max == "00:00"):
        if time_min or time_max:
            details.append(f"<div><dt>시간</dt><dd>{escape_text(time_min)}~{escape_text(time_max)}</dd></div>")

    if tel:
        details.append(f"<div><dt>문의</dt><dd>{escape_text(tel)}</dd></div>")

    return (
        f"<article{closed_class}>"
        f"<p class=\"status\">{escape_text(status)}</p>"
        f"<h3>{name}</h3>"
        f"<dl>{''.join(details)}</dl>"
        f"<a class=\"official\" href=\"{url}\">공식 예약처에서 확인</a>"
        f"</article>"
    )


def build_cards_block(items: List[Dict[str, Any]]) -> str:
    if not items:
        return "<p>지금 표시할 일정이 없습니다</p>"
    return "<div class=\"cards\">\n" + "\n".join(build_card(item) for item in sort_items(items)) + "\n</div>"


def build_page_html(
    title: str,
    description: str,
    canonical_path: str,
    area_label: str,
    intro_line: str,
    fetched_line: str,
    body_content: str,
    extra_links: str = "",
    stylesheet_path: str = "../style.css",
) -> str:
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape_text(title)}</title>
<meta name="description" content="{escape_text(description)}">
<link rel="canonical" href="{BASE_URL}/{canonical_path}/">
<link rel="stylesheet" href="{stylesheet_path}">
</head>
<body>
<header><a class="brand" href="../">우리 동네 빈자리</a></header>
<main>
<section class="hero" aria-labelledby="title">
<p class="area">{escape_text(area_label)}</p>
<h1 id="title">{escape_text(title.split(" | ")[0])}</h1>
<p>{escape_text(intro_line)}</p>
<p class="stamp">서울시 예약 데이터 기준: {escape_text(fetched_line)}</p>
</section>
<section aria-labelledby="list-title">
<h2 id="list-title">예약 목록</h2>
{body_content}
{extra_links}
<p class="note">{escape_text(SOURCE_NOTE)} {escape_text(SOURCE_CREDIT)}</p>
</section>
</main>
<footer>우리 동네 빈자리 · 서울</footer>
</body>
</html>
"""


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_empty_page_html(
    title: str,
    description: str,
    canonical_path: str,
    area_label: str,
    intro_line: str,
    fetched_line: str,
) -> str:
    return build_page_html(
        title=title,
        description=description,
        canonical_path=canonical_path,
        area_label=area_label,
        intro_line=intro_line,
        fetched_line=fetched_line,
        body_content="<p>지금 표시할 일정이 없습니다</p>",
    )


CATEGORY_BY_MINCLASS = {
    "전시/관람": "museum",
    "역사": "museum",
    "자연/과학": "nature",
    "공원탐방": "park",
    "산림여가": "park",
}


def category_of(item: Dict[str, Any]) -> str:
    if is_kidscafe(item):
        return "kids"
    return CATEGORY_BY_MINCLASS.get(str(item.get("minclass", "")), "make")


def date_only(value: str) -> str:
    parsed = parse_dt(value)
    return parsed.date().isoformat() if parsed else ""


def icon_svg(name: str) -> str:
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-{name}"/></svg>'


def build_mini_card(item: Dict[str, Any]) -> str:
    status = status_of(item)
    category = category_of(item)
    end = date_only(str(item.get("rcpt_end", "")))
    begin = date_only(str(item.get("rcpt_begin", "")))
    attrs = ""
    badges: List[str] = []
    if status == "접수중" and end:
        attrs = f' data-end="{end}"'
        badges.append(f'<span class="badge due">{escape_text(to_month_day(str(item.get("rcpt_end", ""))))} 마감</span>')
    elif status == "접수 예정" and begin:
        attrs = f' data-begin="{begin}"'
        badges.append(f'<span class="badge soon">{escape_text(to_month_day(str(item.get("rcpt_begin", ""))))} 접수 시작</span>')
    else:
        badges.append(f'<span class="badge">{escape_text(status)}</span>')
    if item.get("pay") == "무료":
        badges.append('<span class="badge free">무료</span>')
    place_line = " · ".join(part for part in (str(item.get("place", "") or ""), str(item.get("area", "") or "")) if part)
    target = str(item.get("target", "") or "")
    target_line = f'<span class="meta">{escape_text(target)}</span>' if target else ""
    return (
        f'<a class="mini" href="{escape_text(item.get("url", ""))}"{attrs}>'
        f'<span class="ico c-{category}">{icon_svg(category)}</span>'
        f'<span class="mini-body"><span class="badges">{"".join(badges)}</span>'
        f'<strong>{escape_text(item.get("name", ""))}</strong>'
        f'<span class="meta">{escape_text(place_line)}</span>{target_line}</span></a>'
    )


def build_search_index(path: Path, items: List[Dict[str, Any]], fetched_at: str) -> None:
    rows = []
    for item in items:
        rows.append(
            {
                "n": str(item.get("name", "") or ""),
                "a": str(item.get("area", "") or ""),
                "p": str(item.get("place", "") or ""),
                "t": str(item.get("target", "") or ""),
                "pay": str(item.get("pay", "") or ""),
                "s": status_of(item),
                "c": category_of(item),
                "u": str(item.get("url", "") or ""),
                "e": date_only(str(item.get("rcpt_end", ""))),
                "b": date_only(str(item.get("rcpt_begin", ""))),
            }
        )
    path.write_text(json.dumps({"fetched_at": fetched_at, "items": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build_index_links(
    district_counts: Dict[str, Dict[str, int]],
    kidscafe_count: Dict[str, int],
    free_count: Dict[str, int],
    items: List[Dict[str, Any]],
    fetched_line: str,
    today: dt.date,
) -> str:
    programs = [item for item in items if not is_kidscafe(item)]
    def for_families(item: Dict[str, Any]) -> bool:
        text = str(item.get("name", "")) + str(item.get("target", ""))
        return "단체" not in text and "기관" not in text

    open_items = [item for item in programs if status_of(item) == "접수중"]
    soon_items = [item for item in programs if status_of(item) == "접수 예정"]
    closing = sorted(
        [item for item in open_items if for_families(item) and (parse_dt(str(item.get("rcpt_end", ""))) or dt.datetime.max).date() >= today],
        key=lambda item: (rcpt_end_key(item), str(item.get("name", ""))),
    )[:6]
    opening = sorted(
        [item for item in soon_items if for_families(item)],
        key=lambda item: (parse_dt(str(item.get("rcpt_begin", ""))) or dt.datetime.max, str(item.get("name", ""))),
    )[:4]

    chips: List[str] = []
    for area in DISTRICT_ORDER:
        counts = district_counts.get(area)
        if not counts:
            continue
        chips.append(f'<a class="chip" href="{DISTRICT_SLUGS[area]}/">{area} {counts["total"]}</a>')
    chips.append('<a class="chip" href="#direct">경기 부천</a>')
    chips.append('<span class="chip off">인천·경기·부산 등 준비 중</span>')

    parts = [
        MARKER_START,
        '<section id="results-section" aria-live="polite" hidden>',
        '<div class="sec-head"><h2 id="results-title">검색 결과</h2><button type="button" class="clear" id="results-clear">지우기</button></div>',
        '<div class="minis" id="results"></div>',
        '<p class="note" id="results-note"></p>',
        "</section>",
        '<section aria-label="한눈에 보기">',
        '<div class="block stats">',
        f'<button type="button" class="tile main" data-st="접수중" aria-pressed="false"><span>지금 접수중</span><b>{len(open_items)}</b></button>',
        f'<button type="button" class="tile" data-st="접수 예정" aria-pressed="false"><span>곧 열려요</span><b>{len(soon_items)}</b></button>',
        f'<a class="tile" href="free/"><span>무료 체험</span><b>{free_count["total"]}</b></a>',
        "</div>",
        '<div class="block"><h2>뭐 하고 놀까?</h2><div class="cats">',
        f'<button type="button" class="cat c-museum" data-cat="museum" aria-pressed="false">{icon_svg("museum")}박물관·전시</button>',
        f'<button type="button" class="cat c-nature" data-cat="nature" aria-pressed="false">{icon_svg("nature")}자연·과학</button>',
        f'<button type="button" class="cat c-park" data-cat="park" aria-pressed="false">{icon_svg("park")}공원·숲</button>',
        f'<button type="button" class="cat c-make" data-cat="make" aria-pressed="false">{icon_svg("make")}교육·만들기</button>',
        f'<a class="cat c-kids" href="kidscafe/">{icon_svg("kids")}키즈카페 {kidscafe_count["total"]}</a>',
        f'<a class="cat c-free" href="free/">{icon_svg("free")}무료 모음</a>',
        "</div></div>",
        f'<p class="note">서울시 예약 데이터 기준: {escape_text(fetched_line)}</p>',
        "</section>",
        '<section aria-labelledby="closing-title">',
        '<h2 id="closing-title">서두르세요, 곧 마감</h2>',
        '<div class="minis">' + "\n".join(build_mini_card(item) for item in closing) + "</div>" if closing else "<p>지금 표시할 일정이 없습니다</p>",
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
        '<section aria-labelledby="region-title">',
        '<h2 id="region-title">어느 지역이 궁금하세요?</h2>',
        '<div class="chips">' + "".join(chips) + "</div>",
        f'<p class="note">{escape_text(SOURCE_NOTE)} {escape_text(SOURCE_CREDIT)}</p>',
        "</section>",
        MARKER_END,
    ]
    return "\n".join(parts)


def update_index_html(index_path: Path, block: str) -> None:
    original = index_path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- 서울데이터 시작 -->.*?<!-- 서울데이터 끝 -->", re.DOTALL)
    if not pattern.search(original):
        raise RuntimeError("index.html에서 서울데이터 표시를 찾지 못했습니다.")
    index_path.write_text(pattern.sub(lambda _: block, original), encoding="utf-8")


def build_sitemap(sitemap_path: Path, lastmod_date: str, page_paths: List[str]) -> None:
    urls = [f"{BASE_URL}/"] + [f"{BASE_URL}/{path}/" for path in page_paths]
    body = "\n".join(f"<url><loc>{url}</loc><lastmod>{lastmod_date}</lastmod></url>" for url in urls)
    content = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n"
        f"{body}\n"
        "</urlset>\n"
    )
    sitemap_path.write_text(content, encoding="utf-8")


def count_open(items: List[Dict[str, Any]]) -> int:
    return sum(1 for item in items if status_of(item) == "접수중")


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    data_path = root / "data" / "seoul_programs.json"
    docs = root / "docs"

    payload = json.loads(data_path.read_text(encoding="utf-8"))
    fetched_at = str(payload.get("fetched_at", ""))
    fetched_line, lastmod_date = format_fetched_line(fetched_at)
    items = list(payload.get("items", []))

    by_area: Dict[str, List[Dict[str, Any]]] = {name: [] for name in DISTRICT_SLUGS}
    for item in items:
        area = str(item.get("area", ""))
        if area in by_area:
            by_area[area].append(item)

    district_counts: Dict[str, Dict[str, int]] = {}
    generated_paths: List[str] = []
    created_districts: List[str] = []

    for area, slug in DISTRICT_SLUGS.items():
        district_items = [item for item in by_area[area] if not is_kidscafe(item)]
        target_file = docs / slug / "index.html"
        if district_items:
            kidscafe_count = sum(1 for item in by_area[area] if is_kidscafe(item))
            extra_links = ""
            if kidscafe_count > 0:
                extra_links = f"<p><a href=\"../kidscafe/#{slug}\">서울형 키즈카페 {kidscafe_count}곳 보기</a></p>"
            html_text = build_page_html(
                f"{area} 아이랑 체험 예약 현황 | 우리 동네 빈자리",
                f"{area} 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 정리했습니다. 실제 접수 가능 여부는 공식 예약처에서 확인하세요.",
                slug,
                f"서울 {area}" if area != "서울 전체" else "서울 전체",
                f"{area} 체험 예약 상태를 한눈에 확인하세요.",
                fetched_line,
                build_cards_block(district_items),
                extra_links=extra_links,
            )
            write_text(target_file, html_text)
            district_counts[area] = {"total": len(district_items), "open": count_open(district_items)}
            created_districts.append(area)
            generated_paths.append(slug)
            continue

        if target_file.exists():
            empty_html = build_empty_page_html(
                f"{area} 아이랑 체험 예약 현황 | 우리 동네 빈자리",
                f"{area} 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 정리했습니다.",
                slug,
                f"서울 {area}" if area != "서울 전체" else "서울 전체",
                f"{area} 체험 예약 상태를 한눈에 확인하세요.",
                fetched_line,
            )
            write_text(target_file, empty_html)
            generated_paths.append(slug)

    kidscafe_groups = {
        area: sort_items([item for item in by_area[area] if is_kidscafe(item)])
        for area in DISTRICT_ORDER
        if [item for item in by_area[area] if is_kidscafe(item)]
    }
    if kidscafe_groups:
        parts = []
        for area, group_items in kidscafe_groups.items():
            slug = DISTRICT_SLUGS[area]
            parts.append(f"<h3 id=\"{slug}\">{area}</h3>\n{build_cards_block(group_items)}")
        kidscafe_body = "\n".join(parts)
    else:
        kidscafe_body = "<p>지금 표시할 일정이 없습니다</p>"

    kidscafe_flat = [item for area_items in kidscafe_groups.values() for item in area_items]
    kidscafe_html = build_page_html(
        "서울형 키즈카페 구별 예약 | 우리 동네 빈자리",
        "서울형 키즈카페 예약 상태를 서울시 공공서비스예약 데이터 기준으로 구별 정리했습니다.",
        "kidscafe",
        "서울 전체",
        "서울형 키즈카페 예약 링크를 구별로 모았습니다.",
        fetched_line,
        kidscafe_body,
    )
    write_text(docs / "kidscafe" / "index.html", kidscafe_html)
    generated_paths.append("kidscafe")

    free_groups = {
        area: sort_items([item for item in by_area[area] if not is_kidscafe(item) and item.get("pay") == "무료"])
        for area in DISTRICT_ORDER
        if [item for item in by_area[area] if not is_kidscafe(item) and item.get("pay") == "무료"]
    }
    if free_groups:
        free_parts = []
        for area, group_items in free_groups.items():
            free_parts.append(f"<h3 id=\"{DISTRICT_SLUGS[area]}\">{area}</h3>\n{build_cards_block(group_items)}")
        free_body = "\n".join(free_parts)
    else:
        free_body = "<p>지금 표시할 일정이 없습니다</p>"
    free_flat = [item for area_items in free_groups.values() for item in area_items]
    free_html = build_page_html(
        "서울 무료 어린이 체험 구별 모음 | 우리 동네 빈자리",
        "서울 무료 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 구별 정리했습니다.",
        "free",
        "서울 전체",
        "무료로 참여 가능한 서울 어린이 체험을 구별로 모았습니다.",
        fetched_line,
        free_body,
    )
    write_text(docs / "free" / "index.html", free_html)
    generated_paths.append("free")

    kidscafe_count = {"total": len(kidscafe_flat), "open": count_open(kidscafe_flat)}
    free_count = {"total": len(free_flat), "open": count_open(free_flat)}
    today = dt.datetime.now(KST).date()
    update_index_html(
        docs / "index.html",
        build_index_links(district_counts, kidscafe_count, free_count, items, fetched_line, today),
    )
    build_search_index(docs / "search.json", items, fetched_at)
    build_sitemap(docs / "sitemap.xml", lastmod_date, generated_paths)

    print(
        json.dumps(
            {
                "districts": {area: district_counts[area]["total"] for area in created_districts},
                "kidscafe": kidscafe_count,
                "free": free_count,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
