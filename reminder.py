#!/usr/bin/env python3
"""Reminder brain for the gym tracker.

The site is static, so it publishes its full log to a private ntfy topic on
every change. This script pulls the newest snapshot, caches it locally, and
prints ONE short reminder for Telegram.

Contract for a no_agent cron: non-empty stdout is delivered verbatim, empty
stdout delivers nothing. So we print nothing when there is nothing to say
(this week is already at target and already celebrated).
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta

TOPIC = "gymres-txms7r7vromw2r2qg84v"
URL = f"https://ntfy.sh/{TOPIC}/json?poll=1&since=all"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "gym_state.json")

# Phone push is sent by a small Node helper that owns the VAPID keys.
# Missing Node or a missing helper must never stop the Telegram copy.
PUSH_DIR = os.environ.get("GYM_PUSH_DIR", r"C:\Hermes_Workspace\gym-push")
PUSH_JS = os.path.join(PUSH_DIR, "push.js")
PUSH_LOG = os.path.join(HERE, "push_log.txt")


def push(text):
    """Fire the same text at the phone over Web Push. Never raises, never prints."""
    stamp = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    try:
        if not os.path.isfile(PUSH_JS):
            return "no-helper"
        node = shutil.which("node") or r"C:\Program Files\nodejs\node.exe"
        r = subprocess.run([node, PUSH_JS, text], capture_output=True, timeout=60)
        out = (r.stdout or b"").decode("utf-8", "replace").strip()[:400]
        line = f"{stamp} rc={r.returncode} {out}\n"
    except Exception as exc:  # noqa: BLE001 - a push failure is never fatal
        line = f"{stamp} ERROR {exc!r}\n"
    try:
        with open(PUSH_LOG, "a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        pass
    return line.strip()

TARGET = 3
START = date(2026, 12, 7)     # first tracked Monday
END = date(2026, 12, 31)
SITE = "https://ct1730.github.io/gym-resolution/"
STALE_HOURS = 36


def fetch_latest():
    """Newest snapshot the phone published, or None if unreachable/empty."""
    req = urllib.request.Request(URL, headers={"User-Agent": "gymreminder/1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read().decode("utf-8", "replace")
    best = None
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            env = json.loads(line)
        except ValueError:
            continue
        if env.get("event") != "message":
            continue
        try:
            payload = json.loads(env.get("message", ""))
        except ValueError:
            continue
        if not isinstance(payload, dict) or "d" not in payload:
            continue
        ts = int(payload.get("ts") or 0)
        days = [d for d in payload.get("d", []) if isinstance(d, str) and len(d) == 10]
        if best is None or ts > best["ts"]:
            best = {"ts": ts, "d": days}
    return best


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    days = raw.get("d")
    ts = raw.get("ts")
    return {
        "d": days if isinstance(days, list) else [],
        "ts": ts if isinstance(ts, int) else 0,
        "announced": raw.get("announced") or "",
    }


def save_state(st):
    try:
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump(st, f)
    except OSError:
        pass


def monday(d):
    return d - timedelta(days=d.weekday())


def plural(n, word, many=None):
    return f"{n} {word if n == 1 else (many or word + 's')}"


def week_end(wm):
    return wm + timedelta(days=6)


def count_week(log, wm):
    return sum(1 for d in log if wm <= date.fromisoformat(d) <= week_end(wm))


def build(st, stale, today):
    log = {d for d in st["d"]}
    wm = monday(today)
    n = count_week(log, wm)
    # days left in this week, never past the year-end deadline
    left_in_week = min(7 - today.weekday(), (END - today).days + 1)
    days_to_end = (END - today).days
    total = len(log)

    if days_to_end == 0:
        year_line = "Today's the last day of the year."
    elif days_to_end == 1:
        year_line = "1 day left in the year."
    else:
        year_line = f"{days_to_end} days left in the year."

    if today > END:
        return (
            f"That's a wrap on the year \U0001F389 You logged {plural(total, 'session')} "
            f"between 7 Dec and 31 Dec.\n{SITE}"
        )

    # week-by-week streak; the in-progress week can only add, never break it
    streak = 0
    probe = wm
    while probe >= START:
        if count_week(log, probe) >= TARGET:
            streak += 1
        elif probe != wm:
            break
        probe -= timedelta(days=7)

    head = ""
    if stale:
        if not st["ts"]:
            head = (
                "I haven't seen your tracker yet — open the page once so I can read "
                "your log.\n\n"
            )
        else:
            seen = datetime.fromtimestamp(st["ts"] / 1000.0).strftime("%a %d %b")
            head = (
                f"\u26a0\ufe0f Last sync from your tracker was {seen}, so this count may be "
                f"stale. Open the page once and it re-syncs.\n\n"
            )

    if n >= TARGET:
        body = f"Week done — {n}/{TARGET} \u2705"
        if streak > 1:
            body += f" and {plural(streak, 'week')} in a row"
        done_lines = [body]
        if today.weekday() <= 3:
            done_lines.append("Anything extra from here is a bonus.")
        done_lines.append(year_line)
        done_lines.append(SITE)
        return head + "\n".join(done_lines)

    need = TARGET - n
    if left_in_week == 0:
        if need == 1:
            slots = "That's the week gone — it finished 1 session short."
        else:
            slots = f"That's the week gone — {need} short. Next week is a clean slate."
    elif left_in_week < need:
        slots = (
            f"Only {plural(left_in_week, 'day')} left this week, so {need} won't fit — "
            f"bank what you can."
        )
    elif left_in_week == need:
        slots = f"{plural(left_in_week, 'day')} left, so you need every one of them."
    else:
        slots = f"{plural(left_in_week, 'day')} left in the week, so there's room."

    lines = [
        f"You're at {n}/{TARGET} this week — {plural(need, 'session')} to go.",
        slots,
    ]
    if total == 0:
        lines.append("Nothing logged at all yet. First one is the hard one — go today.")
    lines.append(year_line)
    lines.append(SITE)
    return head + "\n".join(lines)


def emit(text):
    """Write UTF-8 with plain LF endings (Windows text mode would add CRs)."""
    data = text.encode("utf-8") + b"\n"
    buf = getattr(sys.stdout, "buffer", None)
    if buf is not None:
        buf.write(data)
        buf.flush()
    else:
        sys.stdout.write(text + "\n")


def main():
    today = date.today()
    st = load_state()

    stale = False
    try:
        latest = fetch_latest()
    except Exception:
        latest = None
    if latest and latest["ts"] >= st["ts"]:
        st["d"], st["ts"] = latest["d"], latest["ts"]
    elif latest is None:
        stale = True

    if st["ts"]:
        age_h = (time.time() - st["ts"] / 1000.0) / 3600.0
        stale = stale or age_h > STALE_HOURS
    else:
        stale = True

    wm = monday(today)
    n = count_week({d for d in st["d"]}, wm)

    # already at target and already celebrated this week -> say nothing
    if n >= TARGET and st["announced"] == wm.isoformat():
        save_state(st)
        return 0

    msg = build(st, stale, today)
    if n >= TARGET:
        st["announced"] = wm.isoformat()
    save_state(st)
    push(msg)
    emit(msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
