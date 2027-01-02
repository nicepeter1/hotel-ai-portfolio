# No.04_2/2 — draft. Attach assets/GEO_Lab_No04_KO.mp4 (4:5, 75 s) as the post video.

**[𝗪𝗞- 𝗖𝗼𝗺𝗺𝗲𝗿𝗰𝗶𝗮𝗹 𝗔𝗜 𝗣𝗿𝗼𝗷𝗲𝗰𝘁 𝗡𝗼.𝟬𝟰_𝟮/𝟮 | 주말-커머셜 𝗔𝗜 프로젝트 𝗡𝗼.𝟬𝟰_𝟮/𝟮]**
📌 AI에게 물으면, 우리 호텔이 나올까? (결론)

어제 던진 질문 3개, 가상 호텔 3곳 × 손님 질문 30개 × 4,500개 AI 답변으로 답합니다.

① 몇 개에서 추천될까?
→ 30개 중 5개. '부산 커플 호텔'처럼 대표 질문엔 나오지만, '오션뷰에 욕조'처럼 구체적인 질문에선 거의 다 빠졌습니다.

② 왜 빠질까?
→ 67%는 채널마다 다른 정보(OTA에 남은 옛 정보), 33%는 사실이 안 적힌 감성 문구.
추천돼도 틀린 정보가 따라붙었습니다 (제주 리조트 답변의 32%).

③ 고치면 오를까?
→ AI 추천 점유율 15% → 80%
• 구조화 데이터만 57% · FAQ만 60% · OTA 정보 일관성만 66%
• 가장 먼저 할 일은 새 콘텐츠가 아니라, OTA에 남은 틀린 정보 정리

광고 자리와 OTA 앱 자리는 전후 모두 0%. 광고비 없이 움직일 수 있는 곳은 '답변 속 추천'뿐이었습니다.

🧪 RAG 기반 AI 검색 샌드박스 + 조건별 900개 답변 A/B 측정. 실제 서비스의 수치가 아니라 방향과 우선순위를 본 실험입니다.
🤖 실제 LLM(Claude)에게 같은 자료로 답변을 쓰게 해도 8% → 78% (샌드박스와 95% 일치). 개선 전 LLM은 '겨울엔 수영장 폐쇄, 유료 주차' 같은 OTA의 옛 정보를 손님에게 그대로 전달했습니다.

어제 ③을 예상해 주신 분들, 맞히셨나요?

—
I asked 30 guest questions about 3 synthetic hotels across 4,500 AI answers.
① Before: named in 5 of 30. Found on generic questions, missing on specific ones.
② 67% of misses: channels disagreed (outdated OTA info). 33%: the fact was never written down.
③ Share of AI Voice 15% → 80%. Biggest single fix: consistent OTA info (66%), ahead of FAQ (60%) and schema (57%).
Ad slots and OTA cards stayed at 0%. The organic answer was the only place to move without ad spend.
A real LLM (Claude) writing answers from the same pages: 8% → 78%, 95% agreement with the sandbox. Before the fixes it passed outdated OTA info to guests as fact.
A sandbox built for direction and priority, not ChatGPT's numbers.

All data is public or synthetic. Built and tested without any guest, hotel or company data.
모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.

#GEO #HotelAI #Hospitality #RAG

---
**First comment**
Dashboard (KO/EN) / 대시보드: https://claude.ai/artifact/KrkCR1eyGEkMcV2FJeejK5 (share before posting)
Code / 코드: https://github.com/nicepeter1/hotel-ai-portfolio/tree/main/projects/geo-lab
No.04_1/2 (background / 배경): (link to yesterday's post)

