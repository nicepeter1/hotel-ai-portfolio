# Public sources for sales signals | 세일즈 신호 공공 출처

Sites like 나라장터 where public bodies announce the meetings, training, trips and events they will pay for — each one a lead for rooms, meetings or catering.
나라장터처럼 공공기관이 돈을 들여 여는 회의·교육·여행·행사를 미리 공고하는 곳들입니다.

| # | Source | What a hotel finds there | How to get it | Status |
|---|---|---|---|---|
| 1 | **나라장터 입찰공고** (조달청, g2b.go.kr) | 정부·지자체·공공기관·국공립학교의 행사 대행, 워크숍·연수, 숙박 임차, 수련활동·수학여행 용역 | data.go.kr Open API "조달청_나라장터 입찰공고정보서비스" (무료, 인증키) → [`src/g2b.py`](../src/g2b.py) | ✅ Collector built; runs with the user's own key |
| 2 | **자체 전자조달 연계 공고** (국방전자조달, 한국전력 등) | 나라장터 밖 기관 자체 시스템의 공고. 조달청이 나라장터로 연계해 함께 제공 | Same API as #1 (연계 공고 포함) + data.go.kr file "조달청_자체전자조달시스템 입찰공고 내역" | ✅ Covered by #1 |
| 3 | **학교 숙박·수련·수학여행 공고** | 초·중·고 수학여행·수련활동·교육여행 숙박 임차. 소액수의견적은 마감이 1주일 안팎으로 짧음 | Same API as #1 (학교 공고도 나라장터 경유). Filter words: 수학여행·수련·현장체험·교육여행·숙박 | ✅ Covered by #1 (keyword filter) |
| 4 | **나라장터 사전규격 공개** | 입찰 전 단계의 규격 공개 — 공고보다 1~2주 빨리 행사·예산을 알 수 있음 | data.go.kr "조달청_나라장터 사전규격정보서비스" | Next |
| 5 | **학회 연간 일정** (대한의학회 회원학회 등) | 장소 미정 학술대회 → 유치 제안 | Each society's public website (2027 list built) | ✅ In use |
| 6 | **컨벤션센터 행사 일정** (DCC 대전, 청주 OSCO) | 다일 전시·회의 → 참가사·출장자 숙박 블록 | Public calendars (DCC collected; OSCO had no usable calendar for this window) | ✅ DCC / ⏳ OSCO |
| 7 | **지역 MICE 뷰로 유치 소식** (대전관광공사 MICE뷰로, 대전·충청 MICE 얼라이언스) | 유치 확정된 국제회의 (예: PIERS 2027, Carbon 2027) → 수년 앞 블록 선점 | News and bureau announcements | Next |
| 8 | **문체부·한국관광공사 MICE 지원사업 선정** (글로벌 K-컨벤션 육성 등) | 지원 선정 행사 = 규모가 크고 일정이 확정된 행사 | Ministry / KTO announcements | Next |
| 9 | **항공 노선** (청주공항 신규·증편) | 인바운드·아웃바운드 여행사 연계 패키지 | Airline and airport news | ✅ In use |
| 10 | **대형 국제 행사** (2027 충청 세계대학경기대회, ICOLD 2027 대전) | 장기 블록, 조직위·참가단 | Official sites and news | ✅ In use |

Notes
- Every notice is public information. The tracker keeps only public fields (date, agency, title, deadline, budget, link).
- The API key belongs to the user and is never stored in this repo. The collector asks for it at run time.
- Private aggregators (bid-analysis services) were not used: they repackage the same 나라장터 data behind sign-up walls.
