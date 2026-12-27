#!/usr/bin/env python3
"""公式ページが変わっていないかを見る（2026-12-28）。使い方: python3 check_official.py
①official_sources.json の数字が、今の公式ページにもあるか ②記事が出典にしているページの題が、前回と同じか
違いがあれば「変わった」と出す。直す時は facts/ と記事と official_sources.json を一緒に直し、python3 check_official.py --save で控えを更新する。
"""
import concurrent.futures as cf, glob, html, json, os, re, subprocess, sys
R = os.path.dirname(os.path.abspath(__file__)); SNAP = os.path.join(R, "facts", "official_titles.json")
def get(u):
    b = subprocess.run(["curl", "-sL", "-m", "25", "-A", "Mozilla/5.0 (Macintosh) Chrome/130", u], capture_output=True).stdout
    if b[:4] == b"%PDF":
        return "PDF %d" % len(b), None
    t = b.decode("utf-8", "replace"); m = re.search(r"(?s)<title[^>]*>(.*?)</title>", t)
    t2 = re.sub(r"(?s)<!--.*?-->|<(script|style|noscript).*?</\1>", "", t)
    return (html.unescape(m.group(1)).strip() if m else "（題なし）"), re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", t2)))
rules = json.load(open(os.path.join(R, "official_sources.json"), encoding="utf-8"))["rules"]
urls = {r[1] for r in rules}
for p in glob.glob(os.path.join(R, "content", "*.md")):
    s = open(p, encoding="utf-8").read(); k = s.find("## 確かめた公式の情報")
    if k >= 0: urls |= set(re.findall(r"\((https?://[^)\s]+)\)", s[k:s.find("\n## ", k + 5)]))
with cf.ThreadPoolExecutor(8) as ex: page = dict(zip(sorted(urls), ex.map(get, sorted(urls))))
old = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
bad = 0
for u, (t, _) in page.items():
    if u in old and old[u] != t: bad += 1; print("変わった（題）:", u, "\n   前:", old[u], "\n   今:", t)
for rx, u, label in rules:
    body = page[u][1]
    if not body or not re.search(r"\d", rx): continue
    n = re.findall(r"\d[\d,\-]*\d", rx)
    if n and n[0] not in body: bad += 1; print("見つからない（画面の表示だけの場合もある）:", label, n[0], u)
if "--save" in sys.argv: json.dump({u: t for u, (t, _) in page.items()}, open(SNAP, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("控えを保存", len(page))
print("見たページ", len(page), "／要確認", bad)
