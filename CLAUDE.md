# 우리 동네 빈자리 — 운영 설명서

강서·부천 어린이 체험과 공식 예약처를 안내하는 공개 사이트. 2026-12-19에 사장님 지시로 ChatGPT(Work)에서 Claude로 운영을 넘겨받음.

## 주소
- 새 주소(Claude 운영): https://dldhks928-stack.github.io/uri-dongne-binjari/  (GitHub 저장소 dldhks928-stack/uri-dongne-binjari, main 브랜치의 docs 폴더만 공개됨)
- 예전 주소(ChatGPT Sites, 12/18 내용에서 멈춤): https://weekend-kids-gangseo-bucheon.fastchestnut6.chatgpt.site/
- 이 폴더(C:\Users\82103\ssulmolab-office\projects\uri-dongne-binjari)가 PC 작업본.

## 파일
- docs\index.html: 체험 목록(카드 하나가 체험 하나). docs\style.css, docs\filters.js(지역·주말 필터, 지난 일정 숨김, 여석 4시간 만료).
- 운영기록.md: 점검할 때마다 한 줄씩 남긴다.

## 운영 규칙 (사장님이 정한 것)
- 정확한 정보가 최우선. 목록만 보지 말고 주최기관 상세 공지에서 날짜·대상·비용·접수 방식을 확인한 뒤 올린다.
- 확인하지 못한 것은 적지 않거나 "공식 예약처에서 확인"으로 둔다. 추측으로 채우지 않는다.
- 목록에 '예약중'이어도 실제 행사일이 지났으면 내린다. 카드의 data-until(마지막 운영일)이 지나면 화면에서 자동으로 숨겨진다.
- 여석은 직접 확인한 회차와 확인 시각이 있을 때만 표시한다: `<p data-verified-seats="12/26 14시 회차 잔여 5석 (12/19 13:00 확인)" data-checked-at="2026-12-19T13:00:00+09:00"></p>` 4시간 지나면 자동으로 "여석은 공식 예약처에서 확인"으로 바뀐다.
- '현장 접수 가능'과 '잔여석 확인됨'은 다른 말이다. 섞어 쓰지 않는다.
- 공식 예약처 확인은 하루 3번(오전 9시·오후 1시·오후 5시 무렵). 바뀐 것이 있을 때만 고쳐 올리고, 상단의 "공식 안내 확인" 날짜는 실제로 확인한 날에만 바꾼다.
- 이 사이트는 예약·결제를 받지 않는다. 광고·제휴 링크는 사장님 결정 전에는 넣지 않는다.

## 새 체험을 찾는 곳
- 강서구 문화시설: https://culture.gangseo.seoul.kr
- 부천시 공공서비스 예약: https://reserv.bucheon.go.kr/site/main/see/list
