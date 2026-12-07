#!/usr/bin/env python3
"""Download prayer times for every region from namoz-vaqti.uz into data/*.json.
Runs on GitHub Actions (daily) so the static page never needs a server or CORS."""
import json, os, re, sys, time, urllib.request, urllib.parse

BASE = "https://namoz-vaqti.uz"
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
UA = {"User-Agent": "prayer-times-static-mirror (GitHub Actions)"}

def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

def regions():
    html = get(f"{BASE}/lotin/namoz-vaqtlari/toshkent-shahri")
    sel = re.search(r'<select name="region"[^>]*>(.*?)</select>', html, re.S).group(1)
    out = []
    for slug, name in re.findall(r'<option value="([^"]+)"[^>]*>([^<]+)', sel):
        out.append({"slug": slug, "name": name.strip().replace("&#039;", "'").replace("&amp;", "&")})
    return out

def main():
    os.makedirs(OUT, exist_ok=True)
    regs = regions()
    print(f"{len(regs)} regions")
    ok = []
    for r in regs:
        q = urllib.parse.urlencode({"region": r["slug"], "lang": "lotin", "period": "year", "format": "json"})
        try:
            d = json.loads(get(f"{BASE}/index.php?{q}"))
            rows = {}
            for row in d["period_table"]:
                dd, mm, yy = row["date"].split(".")
                t = row["times"]
                rows[f"{yy}-{mm}-{dd}"] = [t[k] for k in ("bomdod", "quyosh", "peshin", "asr", "shom", "xufton")]
            if not rows:
                raise ValueError("empty table")
            with open(os.path.join(OUT, f"{r['slug']}.json"), "w") as f:
                json.dump(rows, f, separators=(",", ":"))
            ok.append(r)
        except Exception as e:
            print("skip", r["slug"], e, file=sys.stderr)
        time.sleep(0.4)  # be polite to the source
    if len(ok) < len(regs) * 0.9:
        sys.exit("too many failures, not updating regions.json")
    with open(os.path.join(OUT, "regions.json"), "w") as f:
        json.dump(ok, f, ensure_ascii=False, separators=(",", ":"))
    print("done", len(ok))

if __name__ == "__main__":
    main()
