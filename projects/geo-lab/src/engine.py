"""A small, auditable AI answer engine (RAG sandbox).

retrieve (BM25 over KO/EN tokens + multilingual attribute lexicon)
  -> read evidence per hotel (supported / contradicted / missing for each guest need)
  -> pick up to 3 hotels to recommend (organic answer)
  + a sponsored slot (ad auction) and an OTA app card, tracked separately.

No API key needed. It imitates how answer engines behave in published descriptions:
they favour pages that state facts explicitly, trust consistent facts across sources,
and avoid recommending when sources disagree. It is a model of that behaviour, not ChatGPT.
"""
import math, re, random, json
from collections import defaultdict
from world import ATTR, CONTRA, CITY, HOTELS, AD_BIDS

TOP_K = 10           # passages read per question
ANSWER_SLOTS = 3     # hotels named in one answer
TRUST = {"schema": 1.2, "faq": 1.1, "official": 1.0, "ota": 0.9, "blog": 0.7}


def tokens(text):
    t = text.lower()
    words = re.findall(r"[a-z0-9]+", t)
    ko = re.findall(r"[가-힣]+", t)
    bigrams = [w[i:i + 2] for w in ko for i in range(max(1, len(w) - 1))]
    return words + bigrams


def attr_hits(text, table):
    low = text.lower()
    return {a for a, pats in table.items() if any(p.lower() in low for p in pats)}


def passages(pages):
    out = []
    for p in pages:
        parts = [s.strip() for s in re.split(r"(?<=[.!?。])\s+|(?=Q\. )", p["text"]) if s.strip()]
        # keep passages short, like chunking in RAG (2 sentences per chunk)
        for i in range(0, len(parts), 2):
            out.append(dict(page=p["id"], hotel=p["hotel"], channel=p["channel"], text=" ".join(parts[i:i + 2]),
                            full=p["text"]))
    return out


class BM25:
    def __init__(self, docs, k1=1.4, b=0.75):
        self.docs = [tokens(d) for d in docs]
        self.N = len(self.docs)
        self.avg = sum(map(len, self.docs)) / self.N
        df = defaultdict(int)
        for d in self.docs:
            for w in set(d):
                df[w] += 1
        self.idf = {w: math.log(1 + (self.N - n + .5) / (n + .5)) for w, n in df.items()}
        self.k1, self.b = k1, b

    def score(self, q):
        qt = tokens(q)
        res = []
        for d in self.docs:
            tf = defaultdict(int)
            for w in d:
                tf[w] += 1
            s = 0.0
            for w in qt:
                if w in tf:
                    f = tf[w]
                    s += self.idf.get(w, 0) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            res.append(s)
        return res


def expand(question, needs):
    """Query expansion: add the lexicon for the needs (stand-in for multilingual embeddings)."""
    extra = " ".join(p for a in needs for p in ATTR[a])
    return question + " " + extra


def answer(pages, qid, city, needs, text, rng, temperature=0.25):
    P = passages(pages)
    bm = BM25([p["text"] for p in P])
    q = expand(text, needs)
    scores = bm.score(q)
    # geographic relevance: passages whose page names the asked city get a boost
    for i, p in enumerate(P):
        if any(c in p["full"].lower() for c in CITY[city]):
            scores[i] *= 1.3
        if HOTELS[p["hotel"]]["city"] != city:
            scores[i] *= 0.2
    # small noise = different engines / runs rank slightly differently
    scores = [s * (1 + rng.gauss(0, temperature)) for s in scores]
    top = sorted(range(len(P)), key=lambda i: -scores[i])[:TOP_K]
    read = [P[i] | {"score": scores[i]} for i in top if scores[i] > 0]

    # Evidence per hotel seen in retrieved passages
    ev = defaultdict(lambda: dict(mass=0.0, sup=defaultdict(float), con=defaultdict(float), pages=set()))
    for r in read:
        e = ev[r["hotel"]]
        w = TRUST[r["channel"]]
        e["mass"] += r["score"] * w
        e["pages"].add(r["page"])
        for a in attr_hits(r["text"], ATTR):
            e["sup"][a] += w
        for a in attr_hits(r["text"], CONTRA):
            e["con"][a] += w

    # Reputation: OTA rating + number of independent blog mentions (what "best hotel" answers lean on)
    rep = {}
    for h in ev:
        rating = 0.0
        blogs = 0
        for p in pages:
            if p["hotel"] != h:
                continue
            m = re.search(r"Rating ([0-9]+\.[0-9])", p["text"])
            if m:
                rating = max(rating, float(m.group(1)))
            blogs += p["channel"] == "blog"
        rep[h] = min(1.0, max(0.0, (rating - 8.0) / 1.5)) * 0.7 + min(1.0, blogs / 2) * 0.3

    cand = []
    maxmass = max([e["mass"] for e in ev.values()] + [1e-9])
    for h, e in ev.items():
        if HOTELS[h]["city"] != city:   # never recommend a hotel in another city
            continue
        if not needs:
            coverage, conflict = 1.0, 0
        else:
            ok = 0.0
            conflict = 0
            for a in needs:
                s, c = e["sup"].get(a, 0), e["con"].get(a, 0)
                if s > 0 and c == 0:
                    ok += 1
                elif s > 0 and c > 0:   # sources disagree -> engine hedges
                    ok += 0.25
                    conflict += 1
                elif c > 0:
                    conflict += 1
            coverage = ok / len(needs)
        score = 0.30 * (e["mass"] / maxmass) + 0.55 * coverage + 0.15 * rep[h]
        cand.append((score, h, coverage, conflict))
    cand.sort(reverse=True)
    # An engine only names a hotel when it has some support for what was asked
    organic = [h for s, h, cov, con in cand if (cov >= 0.5 or not needs)][:ANSWER_SLOTS]

    # Sponsored slot: highest bid in the city (OTA or hotel). Separate from the answer.
    sponsor = max(AD_BIDS[city], key=lambda x: x[1] * (1 + rng.gauss(0, 0.05)))[0]
    # OTA app card: the OTA listing with the best rating among retrieved hotels in this city
    ota_ratings = {}
    for p in pages:
        if p["channel"] == "ota" and HOTELS[p["hotel"]]["city"] == city:
            m = re.search(r"Rating ([0-9]+\.[0-9])", p["text"])
            if m:
                ota_ratings[p["hotel"]] = float(m.group(1))
    ota_card = max(ota_ratings, key=ota_ratings.get) if ota_ratings else None

    # What the answer says about each named hotel, for accuracy checks
    claims = {}
    for h in organic:
        e = ev[h]
        said = {a for a in needs if e["sup"].get(a, 0) > 0}
        wrong = {a for a in needs if e["con"].get(a, 0) > e["sup"].get(a, 0)}
        claims[h] = dict(said=sorted(said), wrong=sorted(wrong))

    diag = {}
    for h in HOTELS:
        if HOTELS[h]["city"] != city or h in organic:
            continue
        e = ev.get(h)
        if e is None:
            diag[h] = "not_retrieved"           # the engine never read a page that answers this question
        elif any(e["con"].get(a, 0) > 0 for a in needs):
            diag[h] = "conflicting_info"        # channels disagree (e.g. OTA says paid parking)
        elif needs and any(e["sup"].get(a, 0) == 0 for a in needs):
            diag[h] = "need_not_stated"         # page was read but never states the fact
        else:
            diag[h] = "outranked"
    return dict(qid=qid, organic=organic, sponsor=sponsor, ota_card=ota_card, claims=claims, diag=diag,
                read=[(r["page"], round(r["score"], 2)) for r in read],
                read_text=[dict(hotel=HOTELS[r["hotel"]]["name"], channel=r["channel"], text=r["text"]) for r in read])
