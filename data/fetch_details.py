import json, time, urllib.request, sys, os

BASE = "https://wtvehiclesapi.duckdns.org/api/vehicles/"
OUT = "details"
os.makedirs(OUT, exist_ok=True)

def fetch_one(ident, retries=4):
    path = os.path.join(OUT, ident + ".json")
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    url = BASE + urllib.request.quote(ident)
    for a in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "wt-rp-calc-research/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode("utf-8"))
            json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            return d
        except Exception as e:
            err = str(e)
            if "404" in err:
                json.dump({"error": "404", "identifier": ident}, open(path, "w", encoding="utf-8"))
                return None
            time.sleep(2 * (a + 1))
    print("FAILED", ident, flush=True)
    return None

if __name__ == "__main__":
    ids = sys.argv[1:]
    if not ids and os.path.exists("todo_details.json"):
        ids = json.load(open("todo_details.json", encoding="utf-8"))
    t0 = time.time()
    ok = 0
    for i, ident in enumerate(ids):
        d = fetch_one(ident)
        if d: ok += 1
        if (i + 1) % 25 == 0:
            el = time.time() - t0
            print(f"{i+1}/{len(ids)} ok={ok} elapsed={el:.0f}s rate={(i+1)/el:.2f}/s", flush=True)
        time.sleep(0.12)
    print(f"DONE {ok}/{len(ids)} in {time.time()-t0:.0f}s", flush=True)