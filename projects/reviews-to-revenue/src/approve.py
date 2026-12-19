"""Human approval step. Nothing reaches a guest until a person approves it.

Usage:
  python src/approve.py list
  python src/approve.py approve 3
  python src/approve.py edit 3 "수정한 답글 문구"
  python src/approve.py reject 3 "사유"
  python src/approve.py export          # approved replies -> outbox/approved_replies.md
"""
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(HERE, "outbox", "review_queue.json")
OUT = os.path.join(HERE, "outbox", "approved_replies.md")



def stars(it):
    """'★2/10' on the channel's own scale, or 'no rating' (Naver)."""
    if it.get("rating") in (None, ""):
        return "no rating"
    return f"★{it['rating']}/{it['scale']}" if it.get("scale") else f"★{it['rating']}"

def load():
    with open(QUEUE, encoding="utf-8") as f:
        return json.load(f)


def save(q):
    with open(QUEUE, "w", encoding="utf-8") as f:
        json.dump(q, f, ensure_ascii=False, indent=2)


def find(q, item_id):
    for it in q["items"]:
        if it["id"] == int(item_id):
            return it
    sys.exit(f"No item {item_id}")


def stamp(it, status, **kw):
    it.update(status=status, decided_at=datetime.now().isoformat(timespec="minutes"), **kw)


def main(argv):
    if not argv:
        sys.exit(__doc__)
    cmd, q = argv[0], load()
    if cmd == "list":
        for it in q["items"]:
            print(f"[{it['id']:>2}] {it['status']:<9} {it.get('channel', ''):<12} {stars(it)} {it['review'][:40]}")
            if it["flags"]:
                print(f"      ⚠ {it['note']}")
            elif it.get("draft"):
                print(f"      draft: {it['draft'][:70]}…")
        return
    if cmd == "export":
        ok = [it for it in q["items"] if it["status"] == "approved"]
        lines = ["# Approved replies (ready to post manually)", ""]
        for it in ok:
            lines += [f"## #{it['id']} · {it['channel']} · {stars(it)}",
                      f"> {it['review']}", "", it["final_reply"], ""]
        with open(OUT, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"{len(ok)} approved replies → {OUT}")
        return
    it = find(q, argv[1])
    if cmd == "approve":
        if it["status"] == "escalated":
            sys.exit("Escalated item: write the reply yourself with `edit`, then it counts as approved.")
        stamp(it, "approved", final_reply=it["draft"])
    elif cmd == "edit":
        stamp(it, "approved", final_reply=argv[2], edited=True)
    elif cmd == "reject":
        stamp(it, "rejected", reason=argv[2] if len(argv) > 2 else "")
    else:
        sys.exit(__doc__)
    save(q)
    print(f"#{it['id']} → {it['status']}")


if __name__ == "__main__":
    main(sys.argv[1:])
