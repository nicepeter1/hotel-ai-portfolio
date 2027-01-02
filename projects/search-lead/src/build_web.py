import json
d = json.load(open("data/dashboard.json"))
html = open("src/template.html").read().replace("__DATA__", json.dumps(d, ensure_ascii=False))
open("web/index.html", "w").write(html)
print("web/index.html", len(html))
