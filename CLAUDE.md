# 우리 동네 빈자리 — 운영 설명서

강서·부천 어린이 체험과 공식 예약처를 안내하는 공개 사이트. 2026-12-19에 사장님 지시로 ChatGPT(Work)에서 Claude로 운영을 넘겨받음.

## 주소
- 공식 주소(2026-12-20 사장님이 가비아에서 구매, 1년): https://uribinjari.kr/  — docs\CNAME 파일로 연결. 가비아 DNS에 A 레코드 4개(185.199.108~111.153)와 www CNAME(dldhks928-stack.github.io.) 설정됨. 도메인 만료·연장은 사장님 가비아 계정.
- GitHub 기본 주소(자동으로 공식 주소로 넘어감): https://dldhks928-stack.github.io/uri-dongne-binjari/  (GitHub 저장소 dldhks928-stack/uri-dongne-binjari, main 브랜치의 docs 폴더만 공개됨)
- 예전 주소(ChatGPT Sites, 12/18 내용에서 멈춤): https://weekend-kids-gangseo-bucheon.fastchestnut6.chatgpt.site/
- 이 폴더(C:\Users\82103\ssulmolab-office\projects\uri-dongne-binjari)가 PC 작업본.

## 파일
- docs\index.html: 체험 목록(카드 하나가 체험 하나). docs\style.css, docs\filters.js(지역·주말 필터, 지난 일정 숨김, 여석 4시간 만료).
- 운영기록.md: 점검할 때마다 한 줄씩 남긴다.
- docs\google15b7e61f78309e2e.html: 구글 서치 콘솔 소유 확인 파일. docs\naver1b35dcf6b55a5d95b868c7d623867e1a.html 과 index.html 의 naver-site-verification 메타 태그: 네이버 서치어드바이저 소유 확인용. 모두 지우지 않는다. 구글은 2026-12-20 소유 확인·sitemap 제출 완료.

## 운영 규칙 (사장님이 정한 것)
- 정확한 정보가 최우선. 목록만 보지 말고 주최기관 상세 공지에서 날짜·대상·비용·접수 방식을 확인한 뒤 올린다.
- 확인하지 못한 것은 적지 않거나 "공식 예약처에서 확인"으로 둔다. 추측으로 채우지 않는다.
- 목록에 '예약중'이어도 실제 행사일이 지났으면 내린다. 카드의 data-until(마지막 운영일)이 지나면 화면에서 자동으로 숨겨진다.
- 여석은 직접 확인한 회차와 확인 시각이 있을 때만 표시한다: `<p data-verified-seats="12/26 14시 회차 잔여 5석 (12/19 13:00 확인)" data-checked-at="2026-12-19T13:00:00+09:00"></p>` 4시간 지나면 자동으로 "여석은 공식 예약처에서 확인"으로 바뀐다.
- '현장 접수 가능'과 '잔여석 확인됨'은 다른 말이다. 섞어 쓰지 않는다.
- 공식 예약처 확인은 하루 3번(오전 9시·오후 1시·오후 5시 무렵). 바뀐 것이 있을 때만 고쳐 올리고, 상단의 "공식 안내 확인" 날짜는 실제로 확인한 날에만 바꾼다.
- 이 사이트는 예약·결제를 받지 않는다. 광고·제휴 링크는 사장님 결정 전에는 넣지 않는다.

## 서울 데이터 자동 갱신 (2026-12-19부터)
- 점검할 때마다: ① Cursor 도구(project "uri-dongne-binjari")로 `python tools/collect_seoul.py` 실행(PC 셸은 인터넷이 막혀 있어 Cursor로 돌린다) → ② `python3 tools/build_pages.py` 실행(인터넷 불필요) → ③ 바뀐 게 있으면 Cursor git_save 후 git_push.
- 만들어지는 페이지: docs\강남구~중랑구(자치구별 영문 폴더, 데이터 있는 구만 카드 표시), docs\seoul-all\, docs\kidscafe\, docs\free\ 와 index.html의 `<!-- 서울데이터 시작/끝 -->` 사이, sitemap.xml. 이 부분은 손으로 고치지 말고 스크립트로만 바꾼다.
- index.html의 수작업 카드(부천·겸재정선 등)는 지금처럼 공식 페이지를 직접 확인해서 고친다.
- 인증키는 config\seoul_api_key.txt(사장님이 '서울 인증키 넣기.vbs'로 넣음). 열거나 출력하지 않는다.

## 새 체험을 찾는 곳
- 강서구 문화시설: https://culture.gangseo.seoul.kr
- 부천시 공공서비스 예약: https://reserv.bucheon.go.kr/site/main/see/list

## 성장 계획 (2026-12-19 사장님 승인: "응 뭐라도 해보자")
- 목표: 검색 유입 + 광고 수익. 자세한 조사는 사전조사_성장전략_2026-12-19.md.
- 1순위: 체험 수 늘리기. 서울은 서울시 공공서비스예약 OpenAPI(공공누리 1유형, 출처 표시)로 수집, 부천은 공식 페이지 직접 확인.
- API 인증키는 config\ 폴더(저장소 제외)에만 둔다. 키를 출력하거나 docs\에 넣지 않는다.
- API 상태(접수중·예약마감)는 "서울시 예약 데이터 ○시 기준"으로 기준 시각과 함께 적는다. 잔여석 숫자로 바꿔 쓰지 않는다.
- 다음 단계: 지역·주말·무료·접수 예정 페이지와 체험별 페이지, sitemap 자동 생성. 기존 style.css 유지(전면 개편 아님).
- 사장님 할 일: ① 열린데이터광장 인증키(완료) ② 자체 도메인(완료: uribinjari.kr) ③ 네이버 서치어드바이저·구글 서치 콘솔 로그인(새 주소로 등록).
- 2026-12-20 사장님 방향: 강서·부천 한정이 아니라 전국 대상으로 넓힌다. 첫 화면 구성은 시장조사 후 시안을 보여드리고 정한다.
