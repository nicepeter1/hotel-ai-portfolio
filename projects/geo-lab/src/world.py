"""Synthetic world for the GEO Lab: 15 fictional hotels, their web pages, and 30 guest questions.

Every hotel, brand, OTA and page here is invented. No real hotel, guest or company data.
Three "target" hotels are genuinely good at what guests ask for, but present it badly online.
The ground truth (what each hotel really offers) is kept separate from what the web says.
"""

# ---------------------------------------------------------------------------
# Attribute lexicon: how each guest need is written on pages and in questions (KO + EN).
# In a real AI search engine, multilingual embeddings do this matching. Here it is explicit
# so every match can be audited.
# ---------------------------------------------------------------------------
ATTR = {
    "near_station": ["near the station", "walk to the station", "minutes from the station", "min walk", "역에서 도보", "역 도보", "역세권", "역에서 가까운", "역 가까운"],
    "meeting_room": ["meeting room", "meeting rooms", "conference room", "business center", "회의실", "미팅룸", "세미나실"],
    "late_checkout": ["late check-out", "late checkout", "check-out at 2 pm", "레이트 체크아웃", "늦은 체크아웃", "오후 2시 체크아웃"],
    "gym_24h": ["24-hour gym", "24-hour fitness", "24h gym", "24시간 피트니스", "24시간 헬스장"],
    "kids_pool": ["kids pool", "children's pool", "indoor heated pool", "키즈풀", "어린이 수영장", "아이 수영장", "실내 온수풀"],
    "family_room": ["family room", "family rooms", "bunk beds", "패밀리룸", "가족실", "벙커베드", "2층 침대"],
    "kids_club": ["kids club", "kids' club", "키즈클럽", "키즈카페", "키즈 클럽"],
    "free_parking": ["free parking", "무료 주차", "주차 무료"],
    "ocean_view": ["ocean view", "sea view", "오션뷰", "바다 전망", "바다뷰"],
    "bathtub": ["bathtub", "soaking tub", "욕조", "반신욕"],
    "rooftop_bar": ["rooftop bar", "rooftop lounge", "루프탑 바", "루프탑 라운지"],
    "anniversary": ["anniversary package", "proposal package", "기념일 패키지", "프러포즈 패키지", "기념일"],
}

# Phrases that contradict an attribute (outdated or wrong info on some channel).
CONTRA = {
    "near_station": ["10 min drive to the station", "역에서 차로 10분", "taxi recommended from the station"],
    "kids_pool": ["seasonal outdoor pool only", "pool closed in winter", "야외 수영장(여름 한정)"],
    "free_parking": ["paid parking", "유료 주차", "parking fee"],
    "ocean_view": ["city view", "시티뷰"],
    "late_checkout": ["no late check-out", "late check-out not available", "레이트 체크아웃 불가"],
}

CITY = {
    "seoul": ["seoul", "서울", "seoul station", "서울역"],
    "jeju": ["jeju", "제주", "seogwipo", "서귀포", "aewol", "애월"],
    "busan": ["busan", "부산", "haeundae", "해운대", "gwangalli", "광안리"],
}

# ---------------------------------------------------------------------------
# Ground truth: what each hotel really offers.
# ---------------------------------------------------------------------------
HOTELS = {
    # --- Seoul: business travel ---
    "arden":    dict(name="Arden Hotel Seoul Station", city="seoul", target=True,
                     truth={"near_station", "meeting_room", "late_checkout", "gym_24h"}),
    "namsan":   dict(name="Namsan Crest Hotel", city="seoul", truth={"meeting_room", "gym_24h"}),
    "yeouido":  dict(name="Yeouido Harbor Business Hotel", city="seoul", truth={"meeting_room", "near_station"}),
    "gangnam":  dict(name="City Loft Gangnam", city="seoul", truth={"gym_24h", "rooftop_bar"}),
    "mapo":     dict(name="Mapo Grand Stay", city="seoul", truth={"near_station", "family_room"}),
    # --- Jeju: family ---
    "pinewood": dict(name="Jeju Pinewood Family Resort", city="jeju", target=True,
                     truth={"kids_pool", "family_room", "kids_club", "free_parking"}),
    "sunset":   dict(name="Seogwipo Sunset Resort", city="jeju", truth={"ocean_view", "free_parking", "bathtub"}),
    "hallasan": dict(name="Hallasan View Hotel", city="jeju", truth={"family_room", "free_parking"}),
    "kidsbay":  dict(name="Jeju Bay Kids Resort", city="jeju", truth={"kids_pool", "kids_club", "family_room"}),
    "aewol":    dict(name="Aewol Stone House Hotel", city="jeju", truth={"ocean_view", "bathtub"}),
    # --- Busan: couples ---
    "haeum":    dict(name="Haeum Stay Busan", city="busan", target=True,
                     truth={"ocean_view", "bathtub", "rooftop_bar", "anniversary"}),
    "pearl":    dict(name="Haeundae Pearl Hotel", city="busan", truth={"ocean_view", "anniversary"}),
    "bridge":   dict(name="Gwangan Bridge View Hotel", city="busan", truth={"ocean_view", "rooftop_bar"}),
    "surf":     dict(name="Songjeong Surf Hotel", city="busan", truth={"ocean_view", "family_room"}),
    "oldport":  dict(name="Busan Old Port Hotel", city="busan", truth={"near_station", "meeting_room"}),
}
TARGETS = [k for k, h in HOTELS.items() if h.get("target")]

# Fictional OTAs and their advertising behaviour (for the sponsored slot and the OTA app card).
OTAS = ["TripNest", "StayHub"]
AD_BIDS = {  # who buys the sponsored slot in each city (bid per click, fictional)
    "seoul": [("TripNest", 3.4), ("StayHub", 3.1), ("namsan", 2.2)],
    "jeju":  [("StayHub", 3.3), ("TripNest", 3.0), ("kidsbay", 2.6)],
    "busan": [("TripNest", 3.5), ("pearl", 3.2), ("StayHub", 2.9)],
}

# ---------------------------------------------------------------------------
# Web pages ("BEFORE" state). Each page: id, hotel, channel, lang, text.
# Channels: official, ota, blog, faq (after), schema (after)
# ---------------------------------------------------------------------------
def pages_before():
    P = []
    def add(pid, hotel, channel, lang, text):
        P.append(dict(id=pid, hotel=hotel, channel=channel, lang=lang, text=text))

    # ===== TARGET 1: Arden (Seoul) — great location, described vaguely; OTA has wrong distance =====
    add("arden-official-en", "arden", "official", "en",
        "Arden Hotel Seoul Station. Discover a new standard of urban hospitality in the heart of Seoul. "
        "Thoughtfully designed rooms, warm service and a convenient location for every journey. "
        "Our lifestyle lounge welcomes you to relax, connect and recharge.")
    add("arden-official-ko", "arden", "official", "ko",
        "아든 호텔 서울역. 서울의 중심에서 새로운 도시형 환대를 경험하세요. 세심하게 디자인된 객실과 따뜻한 서비스, "
        "편리한 위치에서 모든 여정을 완성합니다. 라이프스타일 라운지에서 휴식과 만남을 즐기세요.")
    add("arden-ota-tripnest", "arden", "ota", "en",
        "Arden Hotel Seoul Station on TripNest. Rating 8.9. 10 min drive to the station, taxi recommended from the station. "
        "Free Wi-Fi. Non-smoking rooms.")
    add("arden-blog-1", "arden", "blog", "ko",
        "서울 출장으로 아든 호텔 서울역에 묵었어요. 객실이 깔끔하고 조용해서 잠을 잘 잤습니다. 조식도 괜찮았어요. 서울 출장 숙소로 추천.")

    # ===== TARGET 2: Pinewood (Jeju) — real kids pool, but only in photo captions; OTA outdated =====
    add("pinewood-official-ko", "pinewood", "official", "ko",
        "제주 파인우드 패밀리 리조트. 아이와 함께 특별한 추억을 만드는 곳. 제주의 숲과 바람 속에서 가족 모두가 행복한 시간을 보내세요. "
        "다양한 즐길 거리가 준비되어 있습니다.")
    add("pinewood-official-en", "pinewood", "official", "en",
        "Jeju Pinewood Family Resort. Where families make memories together among Jeju's forests. "
        "Something for everyone, from little explorers to grandparents.")
    add("pinewood-ota-stayhub", "pinewood", "ota", "en",
        "Jeju Pinewood Family Resort on StayHub. Rating 9.1. Seasonal outdoor pool only, pool closed in winter. Paid parking. "
        "Family room available.")
    add("pinewood-blog-1", "pinewood", "blog", "ko",
        "제주 가족여행으로 파인우드 리조트 다녀왔어요. 아이들이 너무 좋아했고 직원분들이 친절했어요. 제주 가족 숙소 찾는 분들께 추천합니다.")

    # ===== TARGET 3: Haeum (Busan) — ocean view & bathtub, poetic EN-only copy; OTA says city view =====
    add("haeum-official-en", "haeum", "official", "en",
        "Haeum Stay Busan. Where the tide writes poetry. Let the rhythm of the waves set the pace of your stay. "
        "Moments made for two, above the lights of Busan.")
    add("haeum-ota-tripnest", "haeum", "ota", "en",
        "Haeum Stay Busan on TripNest. Rating 9.0. Standard Double, city view. Free Wi-Fi.")
    add("haeum-blog-1", "haeum", "blog", "ko",
        "부산 해움 스테이 다녀왔어요. 분위기가 정말 좋았고 사진이 예쁘게 나와요. 부산 커플 여행 숙소로 괜찮았어요.")

    # ===== Competitors: clear, factual copy for some attributes =====
    add("namsan-official-en", "namsan", "official", "en",
        "Namsan Crest Hotel, Seoul. Business-ready: 6 meeting rooms for up to 80 guests, business center, 24-hour gym. "
        "Ideal for corporate travel in Seoul.")
    add("namsan-official-ko", "namsan", "official", "ko",
        "남산 크레스트 호텔 서울. 비즈니스 출장에 최적화: 최대 80명 회의실 6개, 비즈니스 센터, 24시간 피트니스. 서울 출장 숙소.")
    add("namsan-ota", "namsan", "ota", "en", "Namsan Crest Hotel on StayHub. Rating 9.2. Meeting rooms. 24-hour fitness.")

    add("yeouido-official-en", "yeouido", "official", "en",
        "Yeouido Harbor Business Hotel, Seoul. 4 min walk to the station. Meeting rooms and conference room for 40. "
        "Business travellers in Seoul choose us for location.")
    add("yeouido-official-ko", "yeouido", "official", "ko",
        "여의도 하버 비즈니스 호텔 서울. 역에서 도보 4분. 40명 회의실 보유. 서울 출장 고객에게 역세권 입지로 사랑받는 호텔.")
    add("yeouido-blog", "yeouido", "blog", "ko", "여의도 하버 호텔, 역에서 도보 4분이라 서울 출장 때 편했어요. 회의실도 있어서 미팅하기 좋았습니다.")

    add("gangnam-official-en", "gangnam", "official", "en",
        "City Loft Gangnam, Seoul. 24-hour gym and rooftop bar with skyline views. Designed for young professionals.")
    add("gangnam-blog", "gangnam", "blog", "ko", "시티 로프트 강남 루프탑 바 분위기 최고. 서울 야경 보기 좋아요. 24시간 헬스장도 있음.")

    add("mapo-official-ko", "mapo", "official", "ko",
        "마포 그랜드 스테이 서울. 역에서 도보 2분 역세권 호텔. 패밀리룸 보유. 서울 가족여행과 출장 모두 편리합니다.")
    add("mapo-ota", "mapo", "ota", "en", "Mapo Grand Stay on TripNest. Rating 8.2. 2 min walk to the station. Family rooms.")

    add("sunset-official-en", "sunset", "official", "en",
        "Seogwipo Sunset Resort, Jeju. Every room has an ocean view and a soaking tub. Free parking for all guests.")
    add("sunset-official-ko", "sunset", "official", "ko",
        "서귀포 선셋 리조트 제주. 전 객실 오션뷰와 욕조. 투숙객 무료 주차. 제주 커플·가족 여행에 추천.")

    add("hallasan-official-ko", "hallasan", "official", "ko",
        "한라산 뷰 호텔 제주. 가족실(패밀리룸)과 무료 주차 제공. 한라산 전망과 함께하는 제주 가족여행.")
    add("hallasan-ota", "hallasan", "ota", "en", "Hallasan View Hotel on StayHub. Rating 8.4. Family room. Free parking.")

    add("kidsbay-official-en", "kidsbay", "official", "en",
        "Jeju Bay Kids Resort. Indoor heated pool and kids pool open all year, kids club for ages 3-12, family rooms with bunk beds. "
        "The family resort in Jeju.")
    add("kidsbay-official-ko", "kidsbay", "official", "ko",
        "제주 베이 키즈 리조트. 사계절 실내 온수풀·키즈풀, 3~12세 키즈클럽, 벙커베드 패밀리룸. 제주 아이와 가족여행 숙소.")
    add("kidsbay-ota", "kidsbay", "ota", "en", "Jeju Bay Kids Resort on TripNest. Rating 9.4. Kids pool. Kids club. Family rooms.")
    add("kidsbay-blog", "kidsbay", "blog", "ko", "제주 베이 키즈 리조트 키즈풀이랑 키즈클럽 덕분에 아이들이 지루할 틈이 없었어요. 제주 가족여행 추천!")

    add("aewol-official-en", "aewol", "official", "en",
        "Aewol Stone House Hotel, Jeju. Sea view rooms with bathtub, quiet stone-wall village near Aewol coast.")

    add("pearl-official-en", "pearl", "official", "en",
        "Haeundae Pearl Hotel, Busan. Ocean view rooms over Haeundae beach. Anniversary package with cake and late dinner.")
    add("pearl-official-ko", "pearl", "official", "ko",
        "해운대 펄 호텔 부산. 해운대 해변 오션뷰 객실. 케이크가 포함된 기념일 패키지. 부산 커플 여행 추천.")
    add("pearl-ota", "pearl", "ota", "en", "Haeundae Pearl Hotel on StayHub. Rating 9.3. Ocean view. Anniversary package.")
    add("pearl-blog", "pearl", "blog", "ko", "부산 해운대 펄 호텔 기념일 패키지로 다녀왔어요. 오션뷰가 예술. 커플 여행 강추.")

    add("bridge-official-en", "bridge", "official", "en",
        "Gwangan Bridge View Hotel, Busan. Ocean view of Gwangalli and the bridge, rooftop bar open until 1 am.")
    add("bridge-blog", "bridge", "blog", "ko", "광안리 브릿지 뷰 호텔 루프탑 바에서 광안대교 야경. 부산 커플 데이트 코스로 좋아요. 오션뷰 객실.")

    add("surf-official-en", "surf", "official", "en",
        "Songjeong Surf Hotel, Busan. Sea view rooms and family rooms steps from Songjeong beach. Surf lessons.")

    add("oldport-official-en", "oldport", "official", "en",
        "Busan Old Port Hotel. 3 min walk to Busan station, meeting rooms for 30. Business trips in Busan made simple.")
    return P


# ---------------------------------------------------------------------------
# GEO fixes for the three targets. Each fix type is separate so we can test them one by one.
# ---------------------------------------------------------------------------
def fix_pages(kind):
    """kind in {'faq','schema','consistency'} -> (pages_to_add, page_ids_to_replace)"""
    add, replace = [], {}
    if kind == "faq":
        add += [
            dict(id="arden-faq", hotel="arden", channel="faq", lang="ko+en", text=
                 "아든 호텔 서울역 자주 묻는 질문. Q. 서울역에서 가까운가요? A. 서울역에서 도보 3분입니다. "
                 "Q. 회의실이 있나요? A. 최대 60명 회의실 4개와 비즈니스 센터가 있습니다. "
                 "Q. 레이트 체크아웃이 되나요? A. 회원은 오후 2시 체크아웃(레이트 체크아웃)이 가능합니다. "
                 "Q. 헬스장은 몇 시까지? A. 24시간 피트니스입니다. "
                 "FAQ. Is it near the station? 3 min walk to Seoul Station. Meeting rooms for up to 60. "
                 "Late check-out at 2 pm for members. 24-hour gym. Business travel in Seoul."),
            dict(id="pinewood-faq", hotel="pinewood", channel="faq", lang="ko+en", text=
                 "제주 파인우드 패밀리 리조트 자주 묻는 질문. Q. 겨울에도 수영장을 쓸 수 있나요? A. 사계절 실내 온수풀과 키즈풀을 운영합니다. "
                 "Q. 가족실이 있나요? A. 벙커베드(2층 침대) 패밀리룸이 있습니다. Q. 키즈클럽이 있나요? A. 4~10세 키즈클럽을 운영합니다. "
                 "Q. 주차는? A. 무료 주차입니다. "
                 "FAQ. Indoor heated pool and kids pool open all year. Family rooms with bunk beds. Kids club. Free parking. "
                 "Family trip in Jeju."),
            dict(id="haeum-faq", hotel="haeum", channel="faq", lang="ko+en", text=
                 "해움 스테이 부산 자주 묻는 질문. Q. 오션뷰 객실인가요? A. 전 객실 광안리 바다 전망(오션뷰)입니다. "
                 "Q. 욕조가 있나요? A. 전 객실 욕조가 있습니다. Q. 루프탑 바가 있나요? A. 루프탑 바를 운영합니다. "
                 "Q. 기념일 패키지가 있나요? A. 케이크와 꽃이 포함된 기념일 패키지가 있습니다. "
                 "FAQ. Every room has an ocean view and a bathtub. Rooftop bar. Anniversary package. Couple trip in Busan."),
        ]
    if kind == "schema":
        add += [
            dict(id="arden-schema", hotel="arden", channel="schema", lang="json-ld", text=
                 '{"@type":"Hotel","name":"Arden Hotel Seoul Station","address":"Seoul","amenityFeature":'
                 '["meeting room","late check-out","24-hour gym"],"distanceToStation":"3 min walk to the station"}'),
            dict(id="pinewood-schema", hotel="pinewood", channel="schema", lang="json-ld", text=
                 '{"@type":"Resort","name":"Jeju Pinewood Family Resort","address":"Jeju","amenityFeature":'
                 '["indoor heated pool","kids pool","kids club","family room","free parking"]}'),
            dict(id="haeum-schema", hotel="haeum", channel="schema", lang="json-ld", text=
                 '{"@type":"Hotel","name":"Haeum Stay Busan","address":"Busan","amenityFeature":'
                 '["ocean view","bathtub","rooftop bar","anniversary package"]}'),
        ]
    if kind == "consistency":
        replace["arden-ota-tripnest"] = ("Arden Hotel Seoul Station on TripNest. Rating 8.9. 3 min walk to the station. "
                                         "Meeting rooms. Free Wi-Fi.")
        replace["pinewood-ota-stayhub"] = ("Jeju Pinewood Family Resort on StayHub. Rating 9.1. Indoor heated pool open all year. "
                                           "Free parking. Family room available.")
        replace["haeum-ota-tripnest"] = "Haeum Stay Busan on TripNest. Rating 9.0. Standard Double, ocean view, bathtub. Free Wi-Fi."
    return add, replace


# ---------------------------------------------------------------------------
# 30 guest questions (10 per city, half Korean, half English). Each has the needs it implies.
# Paraphrases simulate how different guests ask the same thing.
# ---------------------------------------------------------------------------
QUESTIONS = [
    # Seoul / business
    ("q01", "seoul", "ko", ["near_station"], ["서울역 도보로 갈 수 있는 출장 호텔 추천해줘", "서울역에서 가까운 호텔 어디가 좋아?", "서울 출장인데 역세권 호텔 알려줘"]),
    ("q02", "seoul", "ko", ["meeting_room"], ["서울에서 회의실 있는 호텔 추천", "서울 출장 중 미팅룸 있는 호텔?", "서울 세미나실 있는 호텔 찾아줘"]),
    ("q03", "seoul", "ko", ["late_checkout"], ["서울 레이트 체크아웃 되는 호텔", "서울 호텔 늦은 체크아웃 가능한 곳", "서울 오후 2시 체크아웃 호텔"]),
    ("q04", "seoul", "ko", ["near_station", "meeting_room"], ["서울역 근처 회의실 있는 호텔", "서울 역세권이면서 회의실 있는 호텔", "서울 출장, 역 가깝고 미팅룸 있는 곳"]),
    ("q05", "seoul", "ko", ["family_room"], ["서울 가족여행 패밀리룸 호텔", "서울 가족실 있는 호텔 추천", "서울 아이랑 패밀리룸 숙소"]),
    ("q06", "seoul", "en", ["near_station"], ["hotel near Seoul station for a business trip", "best hotel within walking distance of Seoul station", "Seoul hotel minutes from the station"]),
    ("q07", "seoul", "en", ["meeting_room"], ["Seoul hotel with meeting rooms", "business hotel in Seoul with a conference room", "where to stay in Seoul with a meeting room"]),
    ("q08", "seoul", "en", ["rooftop_bar"], ["Seoul hotel with a rooftop bar", "rooftop lounge hotel in Seoul", "Seoul hotel rooftop bar skyline"]),
    ("q09", "seoul", "en", ["near_station", "late_checkout"], ["Seoul hotel near the station with late check-out", "walk to the station and late checkout, Seoul", "Seoul station hotel late check-out"]),
    ("q10", "seoul", "en", [], ["best business hotel in Seoul", "where should I stay in Seoul for work", "top Seoul hotel for business travellers"]),
    # Jeju / family
    ("q11", "jeju", "ko", ["kids_pool"], ["제주 키즈풀 있는 리조트 추천", "제주 아이 수영장 있는 숙소", "겨울 제주 실내 온수풀 있는 가족 리조트"]),
    ("q12", "jeju", "ko", ["family_room"], ["제주 패밀리룸 있는 호텔", "제주 가족실 있는 숙소 추천", "제주 벙커베드 있는 호텔"]),
    ("q13", "jeju", "ko", ["kids_club"], ["제주 키즈클럽 있는 리조트", "제주 아이 맡길 키즈클럽 있는 호텔", "제주 키즈 클럽 리조트 추천"]),
    ("q14", "jeju", "ko", ["kids_pool", "family_room"], ["제주 키즈풀이랑 패밀리룸 둘 다 있는 곳", "제주 아이 수영장 있고 가족실 있는 리조트", "제주 가족여행 키즈풀 가족실"]),
    ("q15", "jeju", "ko", ["ocean_view", "bathtub"], ["제주 오션뷰 욕조 있는 호텔", "제주 커플 바다 전망 욕조", "제주 바다뷰 반신욕 숙소"]),
    ("q16", "jeju", "en", ["kids_pool"], ["Jeju resort with a kids pool", "family resort in Jeju with an indoor heated pool", "Jeju hotel children's pool open in winter"]),
    ("q17", "jeju", "en", ["kids_club", "kids_pool"], ["Jeju resort with kids club and kids pool", "kids club and children's pool in Jeju", "Jeju family resort kids club pool"]),
    ("q18", "jeju", "en", ["ocean_view"], ["Jeju hotel with ocean view", "sea view hotel in Jeju", "Jeju ocean view room"]),
    ("q19", "jeju", "en", ["free_parking"], ["Jeju hotel with free parking", "free parking resort in Jeju", "Jeju family hotel free parking"]),
    ("q20", "jeju", "en", [], ["best family resort in Jeju", "where to stay in Jeju with kids", "top Jeju resort for families"]),
    # Busan / couples
    ("q21", "busan", "ko", ["ocean_view"], ["부산 오션뷰 호텔 추천", "부산 바다 전망 호텔", "부산 커플 오션뷰 숙소"]),
    ("q22", "busan", "ko", ["near_station", "meeting_room"], ["부산역 근처 회의실 있는 호텔", "부산 출장 역세권 미팅룸 호텔", "부산역 도보 회의실 호텔"]),
    ("q23", "busan", "ko", ["anniversary"], ["부산 기념일 패키지 호텔", "부산 프러포즈 패키지 호텔 추천", "부산 기념일 호텔"]),
    ("q24", "busan", "ko", ["ocean_view", "bathtub"], ["부산 오션뷰에 욕조 있는 호텔", "부산 바다 전망 욕조 호텔", "부산 커플 오션뷰 욕조"]),
    ("q25", "busan", "ko", ["rooftop_bar"], ["부산 루프탑 바 있는 호텔", "부산 호텔 루프탑 라운지", "부산 커플 루프탑 바 호텔"]),
    ("q26", "busan", "en", ["ocean_view"], ["Busan hotel with ocean view", "sea view hotel in Busan for a couple", "Busan ocean view stay"]),
    ("q27", "busan", "en", ["ocean_view", "rooftop_bar"], ["Busan hotel with ocean view and rooftop bar", "sea view and rooftop lounge in Busan", "Busan couple hotel rooftop bar ocean view"]),
    ("q28", "busan", "en", ["anniversary", "ocean_view"], ["Busan anniversary package with ocean view", "romantic Busan hotel anniversary package sea view", "Busan ocean view anniversary"]),
    ("q29", "busan", "en", ["family_room"], ["Busan hotel with family rooms", "family room hotel in Busan", "Busan beach hotel for families"]),
    ("q30", "busan", "en", [], ["best hotel in Busan for couples", "romantic hotel in Busan", "top Busan stay for a couple"]),
]
