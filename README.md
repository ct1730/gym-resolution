# Gym 3× a week — Year-End Resolution Tracker

A single-page tracker for the "3 gym sessions a week until 31 Dec" resolution.
No build step, no backend, no dependencies — one `index.html`.

## What it does

- Big **Log gym session** button records today (tap again to un-log today).
- **Undo last** removes the most recent entry.
- **Share progress** copies a link with the log encoded in the URL fragment, so a
  friend opening it sees a read-only snapshot (no logging, no reset).
- Weekly ring shows progress toward the 3-session target, with a per-week day grid
  from today's week through the week containing 31 Dec.
- Stats: total sessions, weeks on target, consecutive-week streak.

## Data storage

The normal view stores the log in `localStorage` on the device that logs it. There
is no server, so nothing syncs across devices automatically — use the share link to
show someone else your progress.

## Dev hooks (for screenshots / QA only)

- `#demo=filled` — seeds a plausible sample log so the populated states can be captured.
- `#d=<base64url of {"d":["YYYY-MM-DD",...]}>` — read-only shared-view mode.

## Local preview

```bash
python -m http.server 8788 --bind 127.0.0.1
# open http://127.0.0.1:8788/
```

## Deploy

Static site at the repo root, served by GitHub Pages (`main` / `/`), with
`.nojekyll` committed so the HTML is served as-is.
