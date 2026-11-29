"""Run inside the analyst pod: analyse the stored cards and print the map. Quotes (collected text) are not printed."""

import json
import sys
import time
import urllib.request


def call(method: str, path: str) -> dict:
    request = urllib.request.Request(f"http://127.0.0.1:8000{path}", method=method, headers={"X-Run-Id": "p0701-demo"})
    with urllib.request.urlopen(request, timeout=900) as reply:
        return json.load(reply)


if "stored" in sys.argv:  # print the map an earlier run saved
    first = call("GET", "/niches")
else:
    started = time.monotonic()
    first = call("POST", "/analyze")
    print(f"POST /analyze took {time.monotonic() - started:.1f}s")
    print("GET /niches identical:", call("GET", "/niches") == first)
print(f"as_of {first['as_of']} | cards {first['cards']} | unclustered {first['unclustered']} | "
      f"niches {len(first['niches'])} | trend sources {first['trend_sources']}")
print("months", " ".join(first["months"]), "(last one unfinished)")
print(f"{'niche':28}{'label':11}{'growth':>8}{'cards':>7}{'gaps':>6}  cards published per month")
for niche in first["niches"]:
    growth = "-" if niche["growth"] is None else f"{niche['growth']:+.2f}"
    counts = " ".join(str(point["count"]) for point in niche["series"])
    name, label, held, found = niche["name"][:27], niche["label"], niche["n_cards"], len(niche["gaps"])
    print(f"{name:28}{label:11}{growth:>8}{held:>7}{found:>6}  {counts}")
print("gap citations (niche, card id, url):")
for niche in first["niches"]:
    for gap in niche["gaps"][:2]:
        print(" ", niche["name"], gap["card_id"], gap["url"])
