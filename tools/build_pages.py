#!/usr/bin/env python3
"""Build Seoul data driven pages from data/seoul_programs.json."""

from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, List

KST = dt.timezone(dt.timedelta(hours=9))
BASE_URL = "https://dldhks928-stack.github.io/uri-dongne-binjari"
SOURCE_NOTE = (
    "상태는 서울시 공공서비스예약 데이터 기준이며 연계 시간 차이가 있을 수 있습니다. "
    "실제 잔여석과 접수 가능 여부는 공식 예약처에서 확인하세요. "
    "이 사이트는 예약이나 결제를 받지 않습니다."
)
SOURCE_CREDIT = "출처 자료: 서울시 공공서비스예약(서울 열린데이터광장, 공공누리 제1유형)."
MARKER_START = "<!-- 서울데이터 시작 -->"
MARKER_END = "<!-- 서울데이터 끝 -->"

STATUS_LABEL = {
    "접수중": "접수중",
    "안내중": "접수 예정",
    "예약마감": "마감",
}
STATUS_ORDER = {"접수중": 0, "접수 예정": 1, "마감": 2}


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
            STATUS_ORDER.get(map_status(str(item.get("status", ""))), 99),
            rcpt_end_key(item),
            str(item.get("name", "")),
        ),
    )


def build_card(item: Dict[str, Any]) -> str:
    status = map_status(str(item.get("status", "")))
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
    intro_line: str,
    fetched_line: str,
    body_content: str,
) -> str:
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape_text(title)}</title>
<meta name="description" content="{escape_text(description)}">
<link rel="canonical" href="{BASE_URL}/{canonical_path}/">
<link rel="stylesheet" href="../style.css">
</head>
<body>
<header><a class="brand" href="../">우리 동네 빈자리</a></header>
<main>
<section class="hero" aria-labelledby="title">
<p class="area">서울 강서 · 양천</p>
<h1 id="title">{escape_text(title.split(" | ")[0])}</h1>
<p>{escape_text(intro_line)}</p>
<p class="stamp">서울시 예약 데이터 기준: {escape_text(fetched_line)}</p>
</section>
<section aria-labelledby="list-title">
<h2 id="list-title">예약 목록</h2>
{body_content}
<p class="note">{escape_text(SOURCE_NOTE)} {escape_text(SOURCE_CREDIT)}</p>
</section>
</main>
<footer>우리 동네 빈자리 · 강서·양천</footer>
</body>
</html>
"""


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def update_style_css(style_path: Path) -> None:
    text = style_path.read_text(encoding="utf-8")
    if "article.closed{" in text:
        return
    suffix = "\narticle.closed{opacity:.6}\n"
    if not text.endswith("\n"):
        text += "\n"
    style_path.write_text(text + suffix, encoding="utf-8")


def build_index_links(counts: Dict[str, Dict[str, int]]) -> str:
    return (
        f"{MARKER_START}\n"
        "<h2>강서·양천 공공 체험 더 보기</h2>\n"
        "<p>"
        f"<a href=\"gangseo/\">강서구 {counts['gangseo']['total']}개 (접수중 {counts['gangseo']['open']}개)</a> · "
        f"<a href=\"yangcheon/\">양천구 {counts['yangcheon']['total']}개 (접수중 {counts['yangcheon']['open']}개)</a> · "
        f"<a href=\"kidscafe/\">서울형 키즈카페 {counts['kidscafe']['total']}곳 (접수중 {counts['kidscafe']['open']}곳)</a> · "
        f"<a href=\"free/\">무료 체험 {counts['free']['total']}개 (접수중 {counts['free']['open']}개)</a>"
        "</p>\n"
        f"{MARKER_END}"
    )


def update_index_html(index_path: Path, counts: Dict[str, Dict[str, int]]) -> None:
    original = index_path.read_text(encoding="utf-8")
    block = build_index_links(counts)

    pattern = re.compile(r"<!-- 서울데이터 시작 -->.*?<!-- 서울데이터 끝 -->", re.DOTALL)
    if pattern.search(original):
        updated = pattern.sub(block, original)
    else:
        needle = "</section>"
        pos = original.rfind(needle)
        if pos == -1:
            raise RuntimeError("index.html에서 </section>을 찾지 못했습니다.")
        updated = original[:pos] + block + "\n" + original[pos:]

    index_path.write_text(updated, encoding="utf-8")


def build_sitemap(sitemap_path: Path, lastmod_date: str) -> None:
    urls = [
        f"{BASE_URL}/",
        f"{BASE_URL}/gangseo/",
        f"{BASE_URL}/yangcheon/",
        f"{BASE_URL}/kidscafe/",
        f"{BASE_URL}/free/",
    ]
    body = "\n".join(f"<url><loc>{url}</loc><lastmod>{lastmod_date}</lastmod></url>" for url in urls)
    content = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n"
        f"{body}\n"
        "</urlset>\n"
    )
    sitemap_path.write_text(content, encoding="utf-8")


def count_open(items: List[Dict[str, Any]]) -> int:
    return sum(1 for item in items if map_status(str(item.get("status", ""))) == "접수중")


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    data_path = root / "data" / "seoul_programs.json"
    docs = root / "docs"

    payload = json.loads(data_path.read_text(encoding="utf-8"))
    fetched_at = str(payload.get("fetched_at", ""))
    fetched_line, lastmod_date = format_fetched_line(fetched_at)
    items = list(payload.get("items", []))

    gangseo = [item for item in items if item.get("area") == "강서구" and not is_kidscafe(item)]
    yangcheon = [item for item in items if item.get("area") == "양천구" and not is_kidscafe(item)]
    kidscafe = [item for item in items if item.get("area") in ("강서구", "양천구") and is_kidscafe(item)]
    free_items = [
        item
        for item in items
        if item.get("area") in ("강서구", "양천구") and not is_kidscafe(item) and item.get("pay") == "무료"
    ]

    gangseo_html = build_page_html(
        "강서구 아이랑 체험 예약 현황 | 우리 동네 빈자리",
        "강서구 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 정리했습니다. 실제 접수 가능 여부는 공식 예약처에서 확인하세요.",
        "gangseo",
        "강서구 체험 예약 상태를 한눈에 확인하세요.",
        fetched_line,
        build_cards_block(gangseo),
    )
    write_text(docs / "gangseo" / "index.html", gangseo_html)

    yangcheon_html = build_page_html(
        "양천구 아이랑 체험 예약 현황 | 우리 동네 빈자리",
        "양천구 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 정리했습니다. 실제 접수 가능 여부는 공식 예약처에서 확인하세요.",
        "yangcheon",
        "양천구 체험 예약 상태를 한눈에 확인하세요.",
        fetched_line,
        build_cards_block(yangcheon),
    )
    write_text(docs / "yangcheon" / "index.html", yangcheon_html)

    kidscafe_groups = {
        "강서구": [item for item in kidscafe if item.get("area") == "강서구"],
        "양천구": [item for item in kidscafe if item.get("area") == "양천구"],
    }
    if kidscafe:
        kidscafe_body = (
            "<h3>강서구</h3>\n"
            + build_cards_block(kidscafe_groups["강서구"])
            + "\n<h3>양천구</h3>\n"
            + build_cards_block(kidscafe_groups["양천구"])
        )
    else:
        kidscafe_body = "<p>지금 표시할 일정이 없습니다</p>"

    kidscafe_html = build_page_html(
        "서울형 키즈카페 강서·양천 예약 | 우리 동네 빈자리",
        "강서구·양천구 서울형 키즈카페 예약 상태를 서울시 공공서비스예약 데이터 기준으로 모았습니다.",
        "kidscafe",
        "강서·양천 서울형 키즈카페 예약 링크를 지역별로 모았습니다.",
        fetched_line,
        kidscafe_body,
    )
    write_text(docs / "kidscafe" / "index.html", kidscafe_html)

    free_html = build_page_html(
        "강서·양천 무료 어린이 체험 | 우리 동네 빈자리",
        "강서구·양천구 무료 어린이 체험 예약 상태를 서울시 공공서비스예약 데이터 기준으로 정리했습니다.",
        "free",
        "무료로 참여 가능한 강서·양천 어린이 체험만 모았습니다.",
        fetched_line,
        build_cards_block(free_items),
    )
    write_text(docs / "free" / "index.html", free_html)

    counts = {
        "gangseo": {"total": len(gangseo), "open": count_open(gangseo)},
        "yangcheon": {"total": len(yangcheon), "open": count_open(yangcheon)},
        "kidscafe": {"total": len(kidscafe), "open": count_open(kidscafe)},
        "free": {"total": len(free_items), "open": count_open(free_items)},
    }
    update_index_html(docs / "index.html", counts)
    update_style_css(docs / "style.css")
    build_sitemap(docs / "sitemap.xml", lastmod_date)

    print(
        json.dumps(
            {
                "gangseo": counts["gangseo"]["total"],
                "yangcheon": counts["yangcheon"]["total"],
                "kidscafe": counts["kidscafe"]["total"],
                "free": counts["free"]["total"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
