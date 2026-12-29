#!/usr/bin/env python3
"""build_index.py — Repurposing-Drugs-in-Oncology index generator.

Usage:
    python3 build_index.py            # regenerate index.html in place

What it does:
    Reads index.html in this same directory as a template and regenerates
    ONLY two regions inside the <script> block, from the data below:
      * the DOCS array  (between <!-- LIST:START --> and <!-- LIST:END -->)
        — this array is what the page renders as section 2 (latest list),
        and it also drives the topic-chip filtering and the map info panel.
      * the map data    (between <!-- MAP-DATA:START --> and <!-- MAP-DATA:END -->)
        — NODES + NODE_INFO + EDGES for the Novak topic map (section 1).
    Everything else in index.html is preserved byte-for-byte: the static
    sections (3. 약물별, 4. 암종별, 5. 자료, 6. 연구자 지도) are NOT
    regenerated — if a new doc belongs in one of those groups, edit that
    section's HTML by hand.

How to add a new document:
    1. Add ONE dict to CURATED below (copy a neighbouring entry), in
       latest-first order. Fill in date (display string), file, title,
       desc (one line), kind, drugs, cancer, tags, topics (map topic ids).
       If it is the first of a community/expert pair, set "pair" to a
       short pair id on BOTH entries and "pair_label" on the FIRST one only.
    2. If it introduces a new map topic, add a NODES entry (pick x/y/r so
       it does not overlap), a NODE_INFO line, and EDGES with short verb
       labels. Line style: "solid" = stated in a doc, "weak" = weak
       evidence / classification level, "gap" = gap candidate, not confirmed.
    3. Run: python3 build_index.py
    4. Check the diff of index.html, then commit index.html + this file.

Notes:
    * Old versions are EXCLUDED from the list on purpose (e.g. the v1
      files superseded by v2/v3). Do not add them to CURATED; they stay
      in the repo untouched, and the footer of index.html says so.
    * Filenames in this repo use MIXED date formats (2026-12-05-...,
      20261129-..., 20261203, 2026-10, 2026, or no date at all), so the
      displayed date always comes from CURATED — never parse it from the
      filename. The same goes for list order: CURATED order is the
      display order.
    * kind -> badge: community = 커뮤니티용, expert = 전문가용,
      single = 단일 문서, report = 리포트, guide = 가이드. If a doc's
      badge label differs (e.g. ChemoThermia "리포트 · 지도"), set
      "badge_label" on that entry to override it.
"""

import json
import re
import sys
from pathlib import Path

BASE = "https://davidkangkr.github.io/Repurposing-Drugs-in-Oncology/"
INDEX = Path(__file__).resolve().parent / "index.html"

KIND_BADGE = {
    "community": ("b-comm", "커뮤니티용"),
    "expert": ("b-exp", "전문가용"),
    "single": ("b-single", "단일 문서"),
    "report": ("b-report", "리포트"),
    "guide": ("b-guide", "가이드"),
}

CURATED = [
    {'date': '2026-12-29', 'file': '2026-12-29_vagus-lens3_community.html', 'title': '미주신경은 신호만이 아니라 물질도 옮길까? — 세 번째 렌즈 이야기', 'desc': '치매 연구의 타우 전파에서 출발해, 용도변경 약의 작용을 미주신경이라는 세 번째 렌즈로도 묻자는 꿈많은사람2의 질문과 그 근거 사건들을 정리한 커뮤니티용 문서. 물질 수송은 아직 검증 대기 가설입니다.', 'kind': 'community', 'drugs': [], 'cancer': '암종 무관', 'tags': ['미주신경', '렌즈 3', '가설', '장-뇌 축'], 'topics': ['evidence'], 'pair': 'vagus-lens3', 'pair_label': '연작 — 미주신경 렌즈 3 커뮤니티용·전문가용 · 2026-12-29'},
    {'date': '2026-12-29', 'file': '2026-12-29_vagus-lens3_expert.html', 'title': '미주신경 렌즈 3 — 신호(3a)와 물질 수송(3b)의 증거 지도', 'desc': '미주신경 신호와 물질 수송을 나눠 장축 45행, 암종별 절단 결과 18행, 참고문헌 90건으로 정리한 전문가용 문서. 약·미생물 산물의 미주신경 화물 수송 직접 증거는 0건입니다.', 'kind': 'expert', 'drugs': [], 'cancer': '암종 무관', 'tags': ['미주신경', '렌즈 3', '증거 등급', '장축'], 'topics': ['evidence'], 'pair': 'vagus-lens3'},
    {'date': '2026-12-14', 'file': '2026-12-14-fenbendazole-cordos2026-lifespan-critical-reading.html', 'title': '펜벤다졸 먹인 늙은 쥐가 더 오래 살았다? — Cordoș 2026, 7단계 비판적 읽기',
     'desc': "펜벤다졸 사료를 평생 먹인 늙은 쥐 26마리의 수명 실험(Antioxidants 2026)을 '논문 비판적 읽기 7단계(실험논문용 v5)'로 읽은 브리핑. 암 연구가 아니며, 대조군 조기 사망·한 군에 우리 3개·특허 이해충돌 신고 누락 — 🟥 전임상 예비 신호.", 'kind': 'single', 'badge_label': '7단계 비판적 읽기', 'drugs': ['펜벤다졸'], 'cancer': '암종 무관',
     'tags': ['펜벤다졸', '노화·수명', '쥐 실험', '비판적 읽기'], 'topics': ['fenben', 'evidence'], 'pair': None},
    {'date': '2026-12-14', 'file': '2026-12-14-antiparasitic-adjunct-drug-dosing-guide.html', 'title': '💊 구충제·보조 약물 한눈에 보는 복용 안내',
     'desc': '하늘의별 님이 정리한 구충제 10종과 보조 약물 14종의 용도, 용량, 식사 타이밍, 부작용, 주의사항을 식사 타이밍 지도, 복용 일정, 위험 조합 표, 약물 카드로 다시 엮은 안내서. 회원 개인의 정리이며 치료 권고가 아닙니다.', 'kind': 'guide', 'drugs': ['펜벤다졸', '메벤다졸', '알벤다졸', '이버멕틴', '니클로사마이드', '이트라코나졸', '메트포르민'], 'cancer': '암종 무관',
     'tags': ['구충제', '보조 약물', '복용법', '식사 타이밍', '위험 조합'], 'topics': ['fenben', 'meben', 'iver', 'niclo', 'presc', 'metformin', 'interact'], 'pair': None},
    {'date': '2026-12-13', 'file': '2026-12-13-repurposed-drug-formulation-patents.html', 'title': "약은 있는데 몸에 안 들어간다 — 용도 변경 약물 '제형' 특허를 조사한 이유와 결과",
     'desc': '메벤다졸·니클로사마이드 등 용도 변경 약물 8종의 제형 특허를 조사했다. 특허는 효능의 증거가 아니라 누가 어디에 돈을 걸었는지의 지도다. 흡수 병목, 약물별 지형, 출원인들이 다양한 제형을 시도한 이유를 일반 독자용으로 풀어 설명한다.', 'kind': 'community', 'drugs': ['메벤다졸', '니클로사마이드', '이버멕틴', '이트라코나졸', '디설피람', '메트포르민', '독시사이클린', '시메티딘'], 'cancer': '암종 무관',
     'tags': ['제형', '특허', '흡수율', '생체이용률'], 'topics': ['meben', 'niclo', 'iver', 'presc', 'metformin'], 'pair': 'patent', 'pair_label': '연작 — 용도 변경 약물 제형 특허 조사 1·2 · 2026-12-13'},
    {'date': '2026-12-13', 'file': '2026-12-13-repurposed-drug-formulation-patents-member.html', 'title': '약은 있는데 몸에 안 들어간다 2 — 약마다 어떤 제형을 시도했을까',
     'desc': '용도 변경 약물 8종의 제형 특허를 회원용으로 요약했다. 약마다 어떤 제형이 시도됐고, 무슨 문제를 풀려고 했고, 어디까지 진짜인지 정리했다.', 'kind': 'community', 'badge_label': '회원용 요약', 'drugs': ['메벤다졸', '니클로사마이드', '이버멕틴', '이트라코나졸', '디설피람', '메트포르민', '독시사이클린', '시메티딘'], 'cancer': '암종 무관',
     'tags': ['제형', '특허', '약물별 요약'], 'topics': ['meben', 'niclo', 'iver', 'presc', 'metformin'], 'pair': 'patent'},
    {'date': '2026-12-13', 'file': '2026-12-13-repurposed-drug-formulation-patents-detail.html', 'title': '용도 변경 약물 제형 특허 상세 자료 — 약물별 제형과 풀려는 문제',
     'desc': '용도 변경 약물 8종의 제형 특허 상세 자료. 약물별로 등록·공개된 제형, 풀려는 문제, 근거 데이터, 권리 상태를 정리했다.', 'kind': 'report', 'badge_label': '상세 자료', 'drugs': ['메벤다졸', '니클로사마이드', '이버멕틴', '이트라코나졸', '디설피람', '메트포르민', '독시사이클린', '시메티딘'], 'cancer': '암종 무관',
     'tags': ['제형', '특허', '권리 상태', '상세 자료'], 'topics': ['meben', 'niclo', 'iver', 'presc', 'metformin'], 'pair': None},
    {'date': '2026-12-12', 'file': '2026-12-12-itraconazole-dual-lens-through-david-hypothesis.html', 'title': '이트라코나졸을 두 가지 눈으로 보기 — 약 자체의 힘, 그리고 종양 속 곰팡이와의 관계',
     'desc': '이트라코나졸 항암 사례를 종양을 직접 치는가, 종양을 돕는 이웃을 끊는가라는 두 가지 눈으로 보는 가설 문서. Aspergillus fumigatus와 폐암 세포를 다룬 Bian·Teng 2026 시험관 연구와 ReDO_DB 자료를 근거로 정리했다. (12-11 판을 12-12에 개정)', 'kind': 'single', 'badge_label': '가설 문서', 'drugs': ['이트라코나졸'], 'cancer': '암종 무관',
     'tags': ['이트라코나졸', '종양 미생물', '곰팡이', '가설'], 'topics': ['presc', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-manufacturing-expert.html', 'title': 'NIC–MgO–HPMC 제조와 니클로사마이드 생체이용률 향상 전략 — 전문가용',
     "desc": "NIC–MgO–HPMC(CP-COV03) GMP 제조법, 이온 결합 기전, 제형 선택 근거와 니클로사마이드 용해도·생체이용률 향상 전략(나노하이브리드·전구약물·지질 제형)을 원문 수치로 정리한 전문가용 문서", 'kind': 'expert', 'drugs': ['니클로사마이드'], 'cancer': '암종 무관',
     'tags': ['니클로사마이드', '제조', '생체이용률', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-manufacturing-community.html', 'title': '니클로사마이드, 왜 안 녹을까? — 제조 과정 이야기',
     'desc': '니클로사마이드가 왜 물에 안 녹는지, 그리고 MgO·HPMC 나노하이브리드, 전구약물, 기름 제형이 흡수를 높이는 원리를 비유와 그림으로 쉽게 설명합니다.', 'kind': 'community', 'drugs': ['니클로사마이드'], 'cancer': '암종 무관',
     'tags': ['니클로사마이드', '제조', '흡수율', '생체이용률'], 'topics': ['niclo'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-spinal-cord-critical-reading.html', 'title': '나노 니클로사마이드로 척수 재생을 하자? — 7단계 비판적 읽기',
     "desc": "나노 니클로사마이드로 척수 재생을 하자는 2026년 관점 논문(WIREs)을 7단계로 비판적으로 읽은 브리핑. 새 실험은 없고, 표 1의 근거 9개 중 척수손상 직접 연구는 심사 전 원고 1편뿐 — 🟥 전임상·가설 단계.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '척수 재생', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-pandemic-preparedness-critical-reading.html', 'title': '니클로사마이드 팬데믹 대비 리뷰 — 7단계 비판적 읽기',
     "desc": "Rejinold·Jin·Choy, Small Science 2026 니클로사마이드 팬데믹 대비 리뷰를 '논문 비판적 읽기 7단계(실험논문용)'로 읽은 커뮤니티 브리핑. 새 실험 없는 리뷰 논문이며, 팬데믹 대비 용도로는 전임상 수준, 사람 근거는 코로나19 2상 임상 1건뿐입니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '팬데믹 대비', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-ecm-pseudo-resistance-critical-reading.html', 'title': 'ECM 가성내성 — 코로나 섬유화와 암 내성을 잇는 제안, 7단계 비판적 읽기',
     "desc": "Rejinold, Jin, Choy의 Chemical Communications 2026 관점 논문 'ECM 가성내성'을 '논문 비판적 읽기 7단계'로 읽은 커뮤니티 브리핑. 수렴 틀은 제안 단계이며, 나노 니클로사마이드의 ECM 효과는 아직 직접 증명되지 않았습니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', 'ECM', '가성내성', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-mpox-critical-reading.html', 'title': '엠폭스 치료제라는데, 엠폭스 실험은 어디에 있나 — 7단계 비판적 읽기',
     "desc": "Rejinold, Jin, Choy, Adv Healthcare Mater 2025 엠폭스 관점 논문을 '논문 비판적 읽기 7단계'로 읽은 커뮤니티 브리핑. 엠폭스 특이 근거는 사실상 없고, 제안 단계의 전임상 논문입니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '엠폭스', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-long-covid-critical-reading.html', 'title': '니클로사마이드 롱코비드 리뷰 — 7단계 비판적 읽기',
     "desc": "Rejinold et al., Small 2025 니클로사마이드 롱코비드 리뷰 논문을 '논문 비판적 읽기 7단계'로 읽은 커뮤니티 브리핑. 새 실험이 없는 리뷰이며, 롱코비드에서의 직접 근거는 0건 — 근거는 전부 세포·동물·다른 질병에서의 외삽입니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '롱코비드', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-mtbio-safety-critical-reading.html', 'title': 'CP-COV03 13주 만성 안전성 동물 연구 — 7단계 비판적 읽기',
     "desc": "Rejinold, Jin, Choy, Materials Today Bio 2025 CP-COV03 13주 만성 안전성 동물 연구를 '논문 비판적 읽기 7단계(실험논문용)'로 읽은 커뮤니티 브리핑. 쥐 1200 mg/kg군 13마리 사망, 개 전 용량에서 구토·설사가 있었지만 결론은 '사망 없음'이라 적고 있습니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '안전성', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-bone-prostate-critical-reading.html', 'title': '니클로사마이드 뼈 표적 전립선암 제안 — 7단계 비판적 읽기',
     "desc": "Rejinold, Jin, Choy, Nano Letters 2025 뼈 표적 전립선암 나노하이브리드 제안 논문(관점/제안, 새 실험 없음)을 '논문 비판적 읽기 7단계(실험논문용)'로 읽은 페이지. 근거 등급 🟥 전임상 — 가설 단계 제안입니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '전립선암',
     'tags': ['니클로사미드', '전립선암', '뼈 전이', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-cp-cov03-rct-critical-reading.html', 'title': '니클로사마이드 나노하이브리드 300명 임상 — 7단계 비판적 읽기',
     "desc": "Kim et al., Nature Communications 2025 니클로사마이드 나노하이브리드(CP-COV03) 300명 무작위 이중맹검 2상 임상을 '논문 비판적 읽기 7단계(실험논문용)'로 읽은 커뮤니티 브리핑. 프로토콜 준수군에서는 증상 호전이 빨랐지만, 전체 분석(ITT)에서는 유의하지 않았습니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', 'CP-COV03', '임상시험', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-nanohybrid-overview.html', 'title': '니클로사마이드, 흡수율을 뚫다 — 최진호 그룹 논문 3편과 그 이후',
     'desc': '니클로사마이드 흡수 문제를 점토 나노하이브리드로 푼 최진호 그룹 2021년 논문 3편 분석과 저자 관계, 2025년 임상시험까지의 흐름', 'kind': 'single', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '나노하이브리드', '저자 관계'], 'topics': ['niclo'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-clay-oral-critical-reading.html', 'title': '니클로사마이드 점토 경구제 — 7단계 비판적 읽기 (논문 ①)',
     "desc": "최진호 그룹 니클로사마이드 점토 경구제 논문(Polymers 2021)을 '논문 비판적 읽기 7단계 — 실험논문용 v5'로 읽은 페이지. 근거 등급 🟥 전임상.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '점토', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-hydrotalcite-oral-critical-reading.html', 'title': '니클로사마이드 하이드로탈사이트 경구제 — 7단계 비판적 읽기',
     "desc": "Choi et al., Pharmaceuticals 2021 하이드로탈사이트–니클로사마이드 경구 제형 논문을 '논문 비판적 읽기 7단계(실험논문용)'로 읽은 커뮤니티 브리핑. 쥐에서 혈중 농도는 올렸지만, 항바이러스 효과는 증명하지 않은 전임상 논문입니다.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '하이드로탈사이트', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-06', 'file': '2026-12-06-niclosamide-injectable-nanohybrid-critical-reading.html', 'title': '주사형 니클로사마이드 나노하이브리드 — 7단계 비판적 읽기 (논문 ③)',
     "desc": "Rejinold 등 2021년 주사형 니클로사마이드 나노하이브리드 논문(Colloids Surf B)을 '논문 비판적 읽기 7단계 — 실험논문용 v5' 틀로 읽은 페이지. 근거 등급 전임상.", 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '암종 무관',
     'tags': ['니클로사미드', '주사형', '비판적 읽기'], 'topics': ['niclo', 'evidence'], 'pair': None},
    {'date': '2026-12-05', 'file': '2026-12-05-niclosamide-canine-osteosarcoma-community.html', 'title': '같은 약, 다른 결과 — 니클로사미드 개 골육종 논문 읽기',
     'desc': '같은 약인데 결과가 달랐던 이유를 따지는 개 골육종 니클로사미드 논문 읽기 (커뮤니티용)', 'kind': 'community', 'drugs': ['니클로사미드'], 'cancer': '개 골육종',
     'tags': ['니클로사미드', '개 골육종'], 'topics': ['niclo'], 'pair': 'niclo', 'pair_label': '짝 문서 — 니클로사미드 개 골육종 · 2026-12-05'},
    {'date': '2026-12-05', 'file': '2026-12-05-niclosamide-canine-osteosarcoma-expert.html', 'title': '니클로사미드 스테아레이트 나노입자 개 골육종 타당성 연구 — 7단계 판독',
     'desc': '경구 실패를 제형(스테아레이트 나노입자)으로 우회한 사례를 7단계로 해부 (전문가용)', 'kind': 'expert', 'drugs': ['니클로사미드'], 'cancer': '개 골육종',
     'tags': ['니클로사미드', '개 골육종', '제형'], 'topics': ['niclo'], 'pair': 'niclo'},
    {'date': '2026-12-04', 'file': 'fenbendazole-critical-reading-community-2026-12-04.html', 'title': '돋보기와 거울로 읽은 논문',
     'desc': '펜벤다졸 부작용 증례보고 한 편을 돋보기와 거울로 읽은 기록 (커뮤니티용)', 'kind': 'community', 'drugs': ['펜벤다졸'], 'cancer': '암종 무관',
     'tags': ['펜벤다졸', '증례보고 읽기'], 'topics': ['fenben', 'evidence'], 'pair': 'crit', 'pair_label': '짝 문서 — 펜벤다졸 증례보고 비판적 읽기 · 2026-12-04'},
    {'date': '2026-12-04', 'file': 'fenbendazole-critical-reading-expert-2026-12-04.html', 'title': '증례보고 비판적 해석 방법론',
     'desc': '한 편의 부작용 증례보고를 해부하고, 그 질문을 프로토콜로 만들기까지 (전문가용)', 'kind': 'expert', 'drugs': ['펜벤다졸'], 'cancer': '암종 무관',
     'tags': ['펜벤다졸', '방법론'], 'topics': ['fenben', 'evidence'], 'pair': 'crit'},
    {'date': '2026-12-03', 'file': 'daily-pills-root10-community-20261203.html', 'title': '매일 먹는 알약으로 암을 막을 수 있을까? — ROOT10 프로토콜 쉽게 읽기',
     'desc': '매일 먹는 알약 몇 개로 암을 막을 수 있을까 — ROOT10 프로토콜 쉽게 읽기', 'kind': 'community', 'drugs': ['ROOT10'], 'cancer': '암종 무관',
     'tags': ['ROOT10', '암 예방'], 'topics': ['root10', 'metformin'], 'pair': 'root10', 'pair_label': '짝 문서 — ROOT10 매일 먹는 알약 · 2026-12-03'},
    {'date': '2026-12-03', 'file': 'daily-pills-root10-expert-20261203.html', 'title': 'ROOT10 프로토콜 심층 분석 — 근거는 1층에서 끝나고, 위층은 외삽이다',
     'desc': 'ROOT10 프로토콜 심층 분석. 근거는 1층에서 끝나고 위층은 외삽이라는 결론', 'kind': 'expert', 'drugs': ['ROOT10'], 'cancer': '암종 무관',
     'tags': ['ROOT10', '근거 등급'], 'topics': ['root10', 'metformin'], 'pair': 'root10'},
    {'date': '2026-11-29', 'file': '20261129-drug-interaction-basics-community-v3.html', 'title': '항암제와 함께 먹는 약·보충제, 어떻게 부딪힐까? — 기초 설명 (초보자용)',
     'desc': '항암제와 함께 먹는 약·보충제가 어떻게 부딪히는지, 기초부터 설명 (초보자용)', 'kind': 'community', 'drugs': ['용도변경 약물', '보충제'], 'cancer': '암종 무관',
     'tags': ['상호작용', '안전성', '기초'], 'topics': ['interact'], 'pair': 'inter', 'pair_label': '짝 문서 — 약물 상호작용 기초 · 2026-11-29 (v3)'},
    {'date': '2026-11-29', 'file': '20261129-drug-interaction-basics-expert-v3.html', 'title': '용도변경 약물·보충제 ↔ 항암제 상호작용: 분류 체계와 근거 판정 — 기초 설명 (전문가용)',
     'desc': '상호작용 분류 체계(K/D 코드)와 근거 판정 방법 (전문가용)', 'kind': 'expert', 'drugs': ['용도변경 약물', '보충제'], 'cancer': '암종 무관',
     'tags': ['상호작용', '분류 체계', '근거 판정'], 'topics': ['interact'], 'pair': 'inter'},
    {'date': '2026-11-23', 'file': 'medical-gaze-ivermectin-fenbendazole-community-2026-11-23-v2.html', 'title': '의사들은 우리의 검색을 어떻게 읽고 있을까? — 이버멕틴·펜벤다졸 논문으로 보는 의료계의 시선',
     'desc': '이버멕틴·펜벤다졸 논문으로 보는 의료계의 시선 — 의사들은 환자의 검색을 어떻게 읽는가 (커뮤니티용, 전문가판 없음)', 'kind': 'community', 'drugs': ['이버멕틴', '펜벤다졸'], 'cancer': '암종 무관',
     'tags': ['이버멕틴', '펜벤다졸', '의료계의 시선'], 'topics': ['iver', 'fenben', 'evidence'], 'pair': None},
    {'date': '2026-11-13', 'file': 'tnbc-repurposed-classes-community-2026-11-13.html', 'title': '오래된 약, 새로운 싸움 — 삼중음성유방암과 용도변경 약물 (커뮤니티용)',
     'desc': '오래된 약, 새로운 싸움 — 삼중음성유방암과 용도변경 약물 6개 약물군 (커뮤니티용)', 'kind': 'community', 'drugs': ['용도변경 약물 6개군'], 'cancer': '삼중음성유방암',
     'tags': ['TNBC', '6개 약물군'], 'topics': ['meben', 'iver', 'metformin', 'presc'], 'pair': 'tnbc', 'pair_label': '짝 문서 — TNBC 용도변경 약물군 · 2026-11-13'},
    {'date': '2026-11-13', 'file': 'tnbc-repurposed-classes-expert-2026-11-13.html', 'title': 'Old Drugs, New Battles — TNBC 용도변경 약물군 심화 분석 (전문가용)',
     'desc': 'TNBC 용도변경 6개 약물군의 기전·근거·병목 심화 분석 (전문가용)', 'kind': 'expert', 'drugs': ['용도변경 약물 6개군'], 'cancer': '삼중음성유방암',
     'tags': ['TNBC', '기전', '근거'], 'topics': ['meben', 'iver', 'metformin', 'presc'], 'pair': 'tnbc'},
    {'date': '2026-11-09', 'file': 'fenbendazole-ovarian-community-20261109-v2.html', 'title': '펜벤다졸과 난소암 — 이번 논문은 무엇이 다른가요? | 커뮤니티판',
     'desc': '펜벤다졸 난소암 연구(BMC Cancer 2024)를 처음 보는 분도 이해할 수 있게 풀어 쓴 해설', 'kind': 'community', 'drugs': ['펜벤다졸'], 'cancer': '난소암',
     'tags': ['펜벤다졸', '난소암'], 'topics': ['fenben'], 'pair': 'fenov', 'pair_label': '짝 문서 — 펜벤다졸 난소암 · 2026-11-09 (v2)'},
    {'date': '2026-11-09', 'file': 'fenbendazole-ovarian-expert-20261109-v2.html', 'title': '펜벤다졸 난소암 전사체 연구 — 기전·용량환산·근거등급 분석 | 전문가판',
     'desc': 'Wang et al. BMC Cancer 2024;24:1593 — 전사체 기전, FDA BSA 기준 HED 환산, 제형·투여경로, 근거 등급과 구조적 한계', 'kind': 'expert', 'drugs': ['펜벤다졸'], 'cancer': '난소암',
     'tags': ['펜벤다졸', '난소암', '용량 환산'], 'topics': ['fenben'], 'pair': 'fenov'},
    {'date': '2026-10-28', 'file': 'fmd-community-2026-10-28.html', 'title': '굶는 척하는 식단, FMD',
     'desc': '단식 모방 식단(FMD)과 암 치료 — 연구자들은 왜 주목하는가 (초보자용 안내)', 'kind': 'community', 'drugs': [], 'cancer': '암종 무관',
     'tags': ['FMD', '식이'], 'topics': ['fmd'], 'pair': 'fmd', 'pair_label': '짝 문서 — FMD 단식 모방 식단 · 2026-10-28'},
    {'date': '2026-10-28', 'file': 'fmd-expert-2026-10-28.html', 'title': 'FMD 임상 번역 노트',
     'desc': 'Fasting-Mimicking Diet: 차별적 스트레스 반응의 임상 번역 — 기전, 병용 매트릭스, 임상 근거 원장, 근거 등급, 한계 (전문가용)', 'kind': 'expert', 'drugs': [], 'cancer': '암종 무관',
     'tags': ['FMD', '기전', '병용'], 'topics': ['fmd'], 'pair': 'fmd'},
    {'date': '2026년', 'file': 'mebendazole-pediatric-low-grade-glioma-2026-v3.html', 'title': '메벤다졸 × 소아 저등급 교종 — 시험관에서 본 가능성과 한계 (2026)',
     'desc': '메벤다졸 × 소아 저등급 교종 — 시험관 연구에서 본 가능성과 한계 (커뮤니티/전문가 구분 없음, 단일 문서)', 'kind': 'single', 'drugs': ['메벤다졸'], 'cancer': '소아 저등급 교종',
     'tags': ['메벤다졸', '소아 저등급 교종'], 'topics': ['meben'], 'pair': None},
    {'date': '2026년 10월', 'file': 'lung-cancer-trials-trend-report-2026-10.html', 'title': '폐암 임상시험 동향 리포트 (2026년 10월)',
     'desc': '지금 폐암 임상시험은 어디로 가고 있나 — 2026년 10월 동향 리포트', 'kind': 'report', 'drugs': [], 'cancer': '폐암',
     'tags': ['폐암', '임상시험 동향'], 'topics': ['trials'], 'pair': None},
    {'date': '날짜 없음', 'file': 'ChemoThermia_author_network_and_papers.html', 'title': 'ChemoThermia 연구진: 저자 관계와 논문 지도',
     'desc': 'ChemoThermia 연구진: 누가, 누구와, 어떤 논문을 냈나 — 저자 관계와 논문 지도 (아래 6. 연구자 지도에도 소개)', 'kind': 'report', 'drugs': ['ChemoThermia'], 'cancer': '암종 무관',
     'tags': ['ChemoThermia', '저자 관계'], 'topics': ['trials'], 'pair': None, 'badge_label': '리포트 · 지도'},
    {'date': '날짜 없음', 'file': 'ReviewFast-Use-Guide.html', 'title': 'ReviewFast 활용 가이드',
     'desc': '용도변경 약물 커뮤니티를 위한 ReviewFast(Jev) 사용 가이드와 1,984편 선별 연습장', 'kind': 'guide', 'drugs': [], 'cancer': '암종 무관',
     'tags': ['ReviewFast', '도구 가이드'], 'topics': ['evidence'], 'pair': None, 'json': True},
]


NODES = [
    {'id': 'fenben', 'label': '펜벤다졸', 'sub': '난소암 · 증례보고', 'x': 140, 'y': 110, 'r': 56},
    {'id': 'evidence', 'label': '근거 읽기', 'sub': '비판적 해석', 'x': 370, 'y': 100, 'r': 56},
    {'id': 'meben', 'label': '메벤다졸·알벤다졸', 'sub': '벤즈이미다졸 계열', 'x': 640, 'y': 110, 'r': 58},
    {'id': 'niclo', 'label': '니클로사미드', 'sub': '개 골육종 · 나노하이브리드', 'x': 885, 'y': 140, 'r': 56},
    {'id': 'metformin', 'label': '메트포르민', 'sub': '대사 접근', 'x': 120, 'y': 320, 'r': 56},
    {'id': 'interact', 'label': '상호작용·안전성', 'sub': '항암제와 겹침', 'x': 500, 'y': 320, 'r': 68, 'hub': True},
    {'id': 'iver', 'label': '이버멕틴', 'sub': '의료계의 시선', 'x': 885, 'y': 320, 'r': 56},
    {'id': 'presc', 'label': '기타 처방약', 'sub': '이트라코나졸 등', 'x': 140, 'y': 540, 'r': 56},
    {'id': 'root10', 'label': 'ROOT10', 'sub': '10개 약물 프로토콜', 'x': 370, 'y': 550, 'r': 58},
    {'id': 'trials', 'label': '임상시험 동향', 'sub': '폐암 리포트', 'x': 640, 'y': 545, 'r': 56},
    {'id': 'fmd', 'label': 'FMD', 'sub': '단식 모방 식단', 'x': 880, 'y': 535, 'r': 56},
]


NODE_INFO = {
    'fenben': '난소암 연구 해설(2편)과 부작용 증례보고 비판적 읽기(2편), 의료계의 시선 문서에 등장합니다. 상호작용 표 묶음 1에도 실려 있습니다. 늙은 쥐 수명 실험(Cordoș 2026)을 7단계로 읽은 문서와 구충제·보조 약물 복용 안내(2026-12-14)도 있습니다.',
    'evidence': '논문을 어떻게 읽을 것인가. 증례보고 비판적 읽기, 니클로사마이드 나노하이브리드 논문 3편의 7단계 비판적 읽기, 의료계의 시선, ReviewFast 활용 가이드가 이 주제에 속합니다. 펜벤다졸 쥐 수명 실험 7단계 읽기와 이트라코나졸 두 렌즈 가설 문서도 이 주제에 속합니다.',
    'meben': '메벤다졸은 소아 저등급 교종 단일 문서의 주제이고, 알벤다졸과 함께 벤즈이미다졸 계열로 TNBC 문서와 상호작용 표 묶음 1에 등장합니다. 제형 특허 조사(2026-12-13)와 구충제·보조 약물 복용 안내(2026-12-14)에도 나옵니다.',
    'niclo': '개 골육종 논문을 커뮤니티용·전문가용 두 편으로 읽었고, 최진호 그룹의 니클로사마이드 나노하이브리드 논문 3편을 7단계 비판적 읽기(점토·하이드로탈사이트 경구제, 주사형)로 읽은 문서와 논문 3편의 흐름·저자 관계를 정리한 분석 문서가 있습니다. 코로나19 대상 사람 임상시험(2025년 Nature Communications, 300명)까지의 흐름은 분석 문서에 정리돼 있고, 그 임상시험 자체도 7단계 비판적 읽기로 따로 읽은 문서가 있습니다. 뼈 표적 전립선암 제안(Nano Letters 2025)도 7단계 비판적 읽기로 따로 읽은 문서가 있습니다. 엠폭스 치료 제안(Adv Healthcare Mater 2025), 척수 재생 제안(WIREs 2026), 13주 만성 안전성 동물 연구(Materials Today Bio 2025), 롱코비드 리뷰(Small 2025)도 7단계 비판적 읽기로 따로 읽은 문서가 있습니다. 광범위 항바이러스 대비 리뷰(Small Science 2026)와 ECM 가성내성 관점 논문(Chem Commun 2026)도 7단계 비판적 읽기로 따로 읽은 문서가 있습니다. NIC–MgO–HPMC 제조 과정과 용해도·생체이용률을 높이는 전략(나노하이브리드·전구약물·지질 제형, 계면활성제, 부형제)을 정리한 제조 과정 이야기(커뮤니티용·전문가용)도 있습니다. 제형 특허 조사(2026-12-13)와 구충제·보조 약물 복용 안내(2026-12-14)에도 나옵니다.',
    'metformin': '단독 문서의 주제는 아니고, TNBC 문서·상호작용 표 묶음 2·ROOT10 프로토콜에 등장하는 대사 접근 약물입니다. 제형 특허 조사와 구충제·보조 약물 복용 안내에도 나옵니다.',
    'interact': '허브 주제. 상호작용 기초 문서(커뮤니티용·전문가용)와 상호작용 표 묶음 1·2가 중심이고, 거의 모든 약물 문서와 이어집니다.',
    'iver': '의료계의 시선 문서의 두 주제 중 하나입니다. TNBC 문서와 상호작용 표 묶음 1에도 포함됩니다. 제형 특허 조사와 구충제·보조 약물 복용 안내에도 나옵니다.',
    'presc': '이트라코나졸·독시사이클린·아지스로마이신·셀레콕시브 등 처방약은 상호작용 표 묶음 2와 TNBC 문서에서 다룹니다. 이트라코나졸을 약 자체의 힘과 종양 속 곰팡이라는 두 렌즈로 본 가설 문서(2026-12-12)가 있고, 제형 특허 조사(2026-12-13)와 구충제·보조 약물 복용 안내(2026-12-14)에도 나옵니다.',
    'root10': '매일 먹는 알약 10가지를 쌓는 예방 프로토콜. 쉽게 읽기와 심층 분석 두 편이 있고, 심층 분석의 결론은 ‘근거는 1층에서 끝나고 위층은 외삽’입니다.',
    'trials': '폐암 임상시험 동향 리포트와 ChemoThermia 저자 지도가 속합니다. 지금 어떤 시험이 어디로 가는지 보는 자리입니다.',
    'fmd': '단식 모방 식단(Fasting-Mimicking Diet). 약이 아니라 식이 접근으로, 커뮤니티용·전문가용 두 편이 있습니다.',
}


EDGES = [
    {'a': 'fenben', 'b': 'evidence', 'label': '증례보고를 읽었다', 'type': 'solid', 'lx': 255, 'ly': 72, 'src': '펜벤다졸 증례보고 비판적 읽기 (2026-12-04, 커뮤니티용·전문가용) — 부작용 증례보고 한 편을 읽는 법을 다룬 문서'},
    {'a': 'fenben', 'b': 'interact', 'label': '간독성이 겹친다', 'type': 'solid', 'lx': 315, 'ly': 222, 'src': '상호작용 표 묶음 1 — 펜벤다졸 항목의 간독성 겹침 (F-1 등)'},
    {'a': 'evidence', 'b': 'iver', 'label': '의료계의 시선을 읽다', 'type': 'solid', 'lx': 685, 'ly': 255, 'src': '의료계의 시선 (2026-11-23) — 이버멕틴·펜벤다졸 논문으로 의사들이 환자의 검색을 어떻게 읽는지 본 문서'},
    {'a': 'meben', 'b': 'interact', 'label': '구충제 묶음에 포함', 'type': 'solid', 'lx': 572, 'ly': 218, 'src': '상호작용 표 묶음 1 — 메벤다졸·알벤다졸이 8개 물질에 포함'},
    {'a': 'niclo', 'b': 'interact', 'label': '표에서 겹침을 본다', 'type': 'solid', 'lx': 725, 'ly': 205, 'src': '상호작용 표 묶음 1 — 니클로사미드가 8개 물질에 포함'},
    {'a': 'iver', 'b': 'interact', 'label': '표 묶음 1에 포함', 'type': 'solid', 'lx': 692, 'ly': 290, 'src': '상호작용 표 묶음 1 — 이버멕틴이 8개 물질에 포함'},
    {'a': 'metformin', 'b': 'interact', 'label': '표 묶음 2에 포함', 'type': 'solid', 'lx': 310, 'ly': 290, 'src': '상호작용 표 묶음 2 — 메트포르민이 12개 물질에 포함'},
    {'a': 'presc', 'b': 'interact', 'label': '처방약 묶음으로 본다', 'type': 'solid', 'lx': 290, 'ly': 425, 'src': '상호작용 표 묶음 2 — 이트라코나졸·독시사이클린 등 처방약 12개 물질의 상호작용 표'},
    {'a': 'metformin', 'b': 'root10', 'label': 'ROOT10에 포함된다', 'type': 'solid', 'lx': 240, 'ly': 458, 'src': 'ROOT10 문서 (2026-12-03) — 메트포르민이 ROOT10 프로토콜 구성 약물에 포함'},
    {'a': 'fmd', 'b': 'interact', 'label': '장내균 경로가 닿는다', 'type': 'solid', 'lx': 690, 'ly': 428, 'src': '상호작용 조사 분류의 D4(장내균) 경로에 FMD가 명시됨 — FMD 문서와 상호작용 기초 문서'},
    {'a': 'evidence', 'b': 'root10', 'label': '근거를 층층이 나눠 읽다', 'type': 'weak', 'lx': 350, 'ly': 320, 'src': 'ROOT10 심층 분석 (2026-12-03, 전문가용) — 프로토콜의 근거를 층별로 나눠 판정한 문서. ‘읽는 법’과의 연결은 분류 수준이라 점선'},
    {'a': 'root10', 'b': 'interact', 'label': '빈틈: 표와 교차 검증 없음', 'type': 'gap', 'lx': 445, 'ly': 400, 'src': '빈틈 후보 — ROOT10 약물 10개와 상호작용 표 묶음 1·2의 교차 검증은 아직 문서로 없습니다'},
    {'a': 'niclo', 'b': 'trials', 'label': '빈틈: 암 임상은 아직', 'type': 'gap', 'lx': 745, 'ly': 300, 'src': '빈틈 후보 — 사람 임상시험은 코로나19(2025년 Nature Communications, 300명)에서 확인됐지만, 암 임상시험으로 이어진 문서는 아직 없습니다'},
]

def js(s):
    """One JS string literal (double-quoted, non-ASCII kept as-is)."""
    return json.dumps(s, ensure_ascii=False)


def js_list(items):
    return "[" + ",".join(js(x) for x in items) + "]"


def render_docs():
    lines = []
    for d in CURATED:
        cls, label = KIND_BADGE[d["kind"]]
        label = d.get("badge_label", label)
        parts = [
            "date:" + js(d["date"]),
            "file:" + js(d["file"]),
            "title:" + js(d["title"]),
            "desc:" + js(d["desc"]),
            "badge:" + js_list([cls, label]),
            "tags:" + js_list(d["tags"]),
            "topics:" + js_list(d["topics"]),
            "pair:" + (js(d["pair"]) if d.get("pair") else "null"),
        ]
        if d.get("pair_label"):
            parts.append("pairLabel:" + js(d["pair_label"]))
        if d.get("json"):
            parts.append("json:true")
        lines.append(" {" + ",".join(parts) + "}")
    return "var DOCS=[\n" + ",\n".join(lines) + "\n];"


def render_nodes():
    lines = []
    for n in NODES:
        parts = [
            "id:" + js(n["id"]),
            "label:" + js(n["label"]),
            "sub:" + js(n["sub"]),
            "x:" + str(n["x"]),
            "y:" + str(n["y"]),
            "r:" + str(n["r"]),
        ]
        if n.get("hub"):
            parts.append("hub:true")
        lines.append(" {" + ",".join(parts) + "}")
    return "var NODES=[\n" + ",\n".join(lines) + "\n];"


def render_info():
    items = list(NODE_INFO.items())
    lines = [
        " " + k + ":" + js(v) + ("," if i < len(items) - 1 else "")
        for i, (k, v) in enumerate(items)
    ]
    return "var NODE_INFO={\n" + "\n".join(lines) + "\n};"


def render_edges():
    lines = []
    for e in EDGES:
        parts = [
            "a:" + js(e["a"]),
            "b:" + js(e["b"]),
            "label:" + js(e["label"]),
            "type:" + js(e["type"]),
            "lx:" + str(e["lx"]),
            "ly:" + str(e["ly"]),
            "src:" + js(e["src"]),
        ]
        lines.append(" {" + ",".join(parts) + "}")
    return "var EDGES=[\n" + ",\n".join(lines) + "\n];"


def replace_region(text, start_marker, end_marker, new_body):
    pat = re.compile(
        r"(" + re.escape(start_marker) + r"\n).*?(\n" + re.escape(end_marker) + r")",
        re.S,
    )
    new_text, n = pat.subn(lambda m: m.group(1) + new_body + m.group(2), text, count=1)
    if n != 1:
        raise SystemExit(f"marker region not found exactly once: {start_marker}")
    return new_text


def main():
    text = INDEX.read_text(encoding="utf-8")
    new_text = replace_region(text, "<!-- LIST:START -->", "<!-- LIST:END -->", render_docs())
    new_text = replace_region(
        new_text,
        "<!-- MAP-DATA:START -->",
        "<!-- MAP-DATA:END -->",
        render_nodes() + "\n" + render_info() + "\n" + render_edges(),
    )
    if new_text != text:
        INDEX.write_text(new_text, encoding="utf-8")
        print(f"index.html updated ({len(CURATED)} docs, {len(NODES)} topics, {len(EDGES)} edges)")
    else:
        print(f"index.html already up to date ({len(CURATED)} docs, {len(NODES)} topics, {len(EDGES)} edges)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
