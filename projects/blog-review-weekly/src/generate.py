"""Synthetic blog posts for a fictional hotel (all names, places and links are invented).

Hotel: 하버앤파인 가람 (Harbour & Pine Garam), city 가람시 (fictional)
Outlets: 파인 키친 (all-day dining: breakfast / lunch / dinner), 리버 라운지 (cafe·lounge), 코르크 바 (wine bar)

Each relevant post carries gold labels (category, polarity) for every opinion sentence,
so the pipeline can be scored. A few posts are deliberately off-topic (other branch,
same words in another business) or outside the date window.
"""
import json, random
from datetime import date, timedelta
from pathlib import Path

random.seed(20261220)
ROOT = Path(__file__).resolve().parents[1]

# (category, polarity, sentence)
OPINIONS = [
    ("조식", "pos", "파인 키친 조식은 메뉴가 다양해서 아이들도 잘 먹었어요."),
    ("조식", "pos", "아침 뷔페에서 바로 구워주는 오믈렛이 정말 맛있었어요."),
    ("조식", "neg", "조식 시간에 사람이 많아서 20분 정도 기다렸어요."),
    ("조식", "neg", "조식 가격이 1인 기준으로는 조금 비싸게 느껴졌어요."),
    ("조식", "pos", "조식 빵 종류가 많고 커피도 괜찮았습니다."),
    ("런치", "pos", "평일 런치 코스가 가격 대비 구성이 좋아서 만족했어요."),
    ("런치", "neg", "점심에 주문한 파스타가 조금 늦게 나와서 아쉬웠어요."),
    ("디너", "pos", "디너 스테이크 굽기가 딱 원하는 대로 나왔어요."),
    ("디너", "pos", "저녁 디저트 플레이트가 예뻐서 기념일 분위기가 났어요."),
    ("디너", "neg", "디너 때 옆 테이블 소리가 커서 대화하기 불편했어요."),
    ("객실", "pos", "객실이 넓고 침구가 깔끔해서 푹 잤어요."),
    ("객실", "pos", "강변 뷰 객실이라 아침 풍경이 최고였어요."),
    ("객실", "neg", "객실 방음이 조금 약해서 복도 소리가 들렸어요."),
    ("객실", "neg", "욕실 수압이 약해서 샤워할 때 불편했어요."),
    ("카페·라운지", "pos", "리버 라운지 라떼가 진하고 맛있었어요."),
    ("카페·라운지", "neg", "라운지 좌석이 부족해서 한참 자리를 찾았어요."),
    ("와인바", "pos", "코르크 바 소믈리에 추천 와인이 음식과 잘 어울렸어요."),
    ("와인바", "neg", "와인 바 글라스 와인 가격은 조금 비쌌어요."),
    ("부대시설", "pos", "피트니스가 24시간이라 출장 중에 편했어요."),
    ("부대시설", "neg", "주차장 안내가 부족해서 입구를 찾기 어려웠어요."),
    ("서비스", "pos", "체크인 직원분이 친절하게 주변 맛집까지 알려주셨어요."),
    ("서비스", "neg", "체크인 대기 줄이 길어서 15분 넘게 기다렸어요."),
]

# Hand-written tricky sentences (negation, mixed tone, no keyword) to keep the score honest
TRICKY = [
    ("조식", "pos", "조식이 비싸지 않을까 걱정했는데 막상 먹어보니 전혀 아깝지 않았어요."),
    ("객실", "neg", "사진만 보면 객실이 넓어 보이는데 실제로는 생각보다 좁았어요."),
    ("디너", "pos", "디너는 기다린 보람이 있는 맛이었어요."),
    ("서비스", "neg", "프런트에 두 번이나 요청했는데 수건이 결국 안 왔어요."),
    ("카페·라운지", "pos", "라운지 창가 자리는 책 읽기 딱이에요."),
]

INTROS = [
    "주말에 가족이랑 하버앤파인 가람 호텔에 다녀왔어요.",
    "가람시 출장 때문에 하버앤파인 가람에서 1박 했습니다.",
    "기념일이라 하버앤파인 가람 호텔 호캉스 다녀온 후기예요.",
    "가람 하버앤파인 파인 키친에서 식사하고 왔어요.",
    "하버앤파인 가람 리버 라운지 카페 들렀다가 쓰는 글.",
]
OUTROS = ["재방문 의사 있어요.", "참고하세요!", "다음엔 다른 계절에 와보려고요.", ""]
NICKS = ["여행하는곰", "주말호캉러", "출장러김대리", "가람맘", "먹는게남는것", "빵순이로그",
         "와인한잔", "아빠랑여행", "커피중독", "강변산책러", "호텔덕후", "느린여행"]

START = date(2026, 12, 19)  # Saturday


def make_posts():
    posts, pid = [], 1000
    pool = OPINIONS[:]
    for i in range(24):
        n = random.choice([1, 2, 2, 3, 3])
        ops = random.sample(pool, n)
        if i < len(TRICKY):
            ops = ops[:1] + [TRICKY[i]]
        d = START + timedelta(days=random.randint(-2, 5))  # some fall outside 12/19–12/23
        body = " ".join([random.choice(INTROS)] + [o[2] for o in ops] + [random.choice(OUTROS)]).strip()
        if i == 3:
            body += " 예약 문의는 010-1234-5678로 하시면 된다고 직원분이 알려주셨어요."
        pid += 1
        posts.append({
            "id": f"P{pid}", "date": d.isoformat(), "author": random.choice(NICKS),
            "title": body[:24] + "…", "url": f"https://blog.example.com/post/{pid}",
            "body": body, "gold_relevant": True,
            "gold": [{"category": c, "polarity": p, "text": t} for c, p, t in ops],
        })
    off_topic = [
        "하버앤파인 부산 오션뷰 객실 후기. 가람이 아니라 부산 지점이에요. 바다 뷰가 최고였어요.",
        "가람시 파인 키친 & 펍 (동네 술집) 후기. 호텔이랑 상관없는 곳이에요. 안주가 맛있었어요.",
        "가람 법무법인 하버 상담 후기입니다. 친절하게 설명해 주셨어요.",
        "가람시 강변 산책로 걷기 좋은 코스 소개. 근처에 호텔도 많아요.",
    ]
    for t in off_topic:
        pid += 1
        posts.append({"id": f"P{pid}", "date": "2026-12-21", "author": random.choice(NICKS),
                      "title": t[:24] + "…", "url": f"https://blog.example.com/post/{pid}",
                      "body": t, "gold_relevant": False, "gold": []})
    random.shuffle(posts)
    return posts


if __name__ == "__main__":
    posts = make_posts()
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "posts.json").write_text(json.dumps(posts, ensure_ascii=False, indent=1))
    print(len(posts), "posts written")
