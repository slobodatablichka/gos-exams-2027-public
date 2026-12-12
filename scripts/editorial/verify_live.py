"""Verify the exact source revision and PDF on deployed site."""
import hashlib
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
manifest = json.loads((ROOT / "scripts/editorial/manifest.json").read_text())
expected = []
expected_json = []
for m in manifest["materials"]:
    if "live_json_url" in m:
        expected_json.append((m["live_json_url"], json.loads((ROOT / m["target"]).read_text())))
        continue
    data = (ROOT / m["source"]).read_bytes()
    marker = f"editorial-managed:{m['id']}:{hashlib.sha256(data).hexdigest()}".encode()
    expected.append((m["url"], marker))
pdf = ROOT / "subjects/liturgics/2027/pdf/introduction.pdf"

def get(url):
    suffix = "&" if "?" in url else "?"
    request = Request(url + suffix + "editorial-check=" + str(time.time_ns()), headers={"Cache-Control": "no-cache", "User-Agent": "Editorial acceptance"})
    with urlopen(request, timeout=15) as result:
        return result.read()

for attempt in range(36):
    try:
        pages = {url: get(url) for url in {u for u, _ in expected}}
        assert all(marker in pages[url] for url, marker in expected), "Source revision not deployed"
        assert all(json.loads(get(url)) == data for url, data in expected_json), "Card data not deployed"
        if any(m["id"] == "liturgics-lesson-01-lecture" for m in manifest["materials"]):
            url = "https://exams.logoscosmos.org/subjects/liturgics/2027/pdf/introduction.pdf"
            assert hashlib.sha256(get(url)).digest() == hashlib.sha256(pdf.read_bytes()).digest(), "PDF revision not deployed"
        print("LIVE PASS: exact editorial revision markers and synchronized PDF", flush=True)
        break
    except Exception as exc:
        print("Waiting for deployment:", str(exc), flush=True)
        time.sleep(10)
else:
    raise SystemExit("Editorial deployment not confirmed")
