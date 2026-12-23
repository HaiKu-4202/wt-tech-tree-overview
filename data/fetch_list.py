import json, time, urllib.request, sys

BASE = "https://wtvehiclesapi.duckdns.org/api/vehicles?limit=200&excludeEventVehicles=false&page="
all_v = []
page = 0
while True:
    url = BASE + str(page)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "wt-rp-calc-research/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            break
        except Exception as e:
            print(f"page {page} attempt {attempt} error: {e}", flush=True)
            time.sleep(3 * (attempt + 1))
    else:
        print("FAILED page", page); sys.exit(1)
    if not data:
        break
    all_v.extend(data)
    print(f"page {page}: +{len(data)} (total {len(all_v)})", flush=True)
    page += 1
    time.sleep(0.3)

json.dump(all_v, open("all_vehicles.json", "w", encoding="utf-8"), ensure_ascii=False)
print("DONE total:", len(all_v))
# quick summary
from collections import Counter
c = Counter(v["country"] for v in all_v)
print("by country:", dict(c))
print("premium:", sum(1 for v in all_v if v["is_premium"]),
      "pack:", sum(1 for v in all_v if v["is_pack"]),
      "squadron:", sum(1 for v in all_v if v["squadron_vehicle"]),
      "market:", sum(1 for v in all_v if v["on_marketplace"]),
      "event:", sum(1 for v in all_v if v.get("event")))