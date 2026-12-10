import urllib.request, hashlib, os, time, sys

URL = "https://ct1730.github.io/gym-resolution/"
LOCAL = r"C:\Hermes_Workspace\gym-resolution\index.html"

def get(url, tries=1):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read()
        except Exception as e:
            err = e
        time.sleep(5)
    return None, str(err).encode()

local_bytes = open(LOCAL, "rb").read()
print("local index.html:", len(local_bytes), "bytes")

status, body = get(URL, tries=40)

for attempt in range(60):
    status, body = get(URL, tries=1)
    if status == 200 and b"Gym 3" in body:
        break
    time.sleep(5)

print("HTTP:", status, "| bytes:", len(body))
print("title present:", b"Year-End Resolution" in body)
print("log button present:", b"Log gym session" in body)
print("share codec present:", b"Share progress" in body)
print("size matches local (+-2%):",
      abs(len(body) - len(local_bytes)) / max(1, len(local_bytes)) < 0.02,
      f"({len(body)} vs {len(local_bytes)})")
print("nojekyll served (index is our html, not README):", b"<html" in body.lower() and b"README" not in body[:400])
sys.exit(0 if status == 200 and b"Log gym session" in body else 1)
