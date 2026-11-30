# event-trader

An agent that watches world news for real-world events (floods, strikes, sanctions, coups, CEO exits or returns...),
works out which listed companies are exposed (directly, through suppliers and customers, or through commodities),
checks whether the price has already moved, and writes it up for you. **Research only: it never places trades.**

## How it works

| Stage | When | What | Model |
|---|---|---|---|
| Collect | hourly | FT + Economist headlines (RSS), BBC, CNBC, MarketWatch, Al Jazeera, Nikkei Asia, GDELT (global news index), GDACS (disasters), USGS (earthquakes), your FT/Economist newsletters from Gmail | none |
| Triage | hourly | Scores every new headline 0-10 for "could this move specific stocks?" and clusters duplicates into events | Haiku 5.5 (cheap) |
| Exposure | hourly, events scoring ≥ 6 (max 3 per run) | Maps 1st/2nd/3rd-order exposed companies, mechanism, materiality, IBKR-tradable instrument; adds 1d/5d price moves | Opus 5.5 |
| Alert | immediately, events scoring ≥ 9 | Emails you the exposure map | none |
| Brief | 07:00 UTC daily | Overview, cross-company themes, per-ticker long/short/watch calls, and a risk-budgeted package | Opus 5.5 |

State (seen items, analysed events, briefs) lives on the `data` branch, so `main` stays clean.
Briefs: `data` branch → `briefs/YYYY-MM-DD.md` and `.json` (the JSON matches the Luka OS dashboard Market tab schema).

## Setup (once)

Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Required | What |
|---|---|---|
| `ANTHROPIC_API_KEY` | yes | console.anthropic.com → API Keys (starts `sk-ant-api03-`) |
| `GMAIL_ADDRESS` | for email + newsletters | your Gmail address |
| `GMAIL_APP_PASSWORD` | for email + newsletters | myaccount.google.com/apppasswords (needs 2-step verification) |
| `BRIEF_TO` | optional | send briefs somewhere other than `GMAIL_ADDRESS` |

Then in FT and Economist account settings, turn on the newsletters and myFT topic alerts you care about. They land in Gmail and the agent reads them.

Test: **Actions → agent → Run workflow** with `sources` (free, checks feeds), then `scan`, then `brief`.

## Tuning

- `config/watchlist.yml`: tickers that always appear in the brief.
- `config/sources.yml`: feeds, GDELT keywords, newsletter senders.
- Env vars (`event_trader/config.py`): `TRIAGE_THRESHOLD`, `ALERT_THRESHOLD`, `MAX_ANALYSES_PER_RUN`, model names.

## Cost (rough)

Triage: a few hundred headlines/hour on Haiku costs cents per day. Exposure: about $0.18 per Opus analysis, at most 3 per run,
plus about $0.50 for the daily brief. Expect roughly $3-8/day on a busy news day; the hard ceiling at defaults is about $13/day.
Lower `MAX_ANALYSES_PER_RUN` or raise `TRIAGE_THRESHOLD` to cut it, and set a monthly spend limit in the Anthropic console.
GitHub Actions: hourly runs use ~1,000-1,500 of the 2,000 free private-repo minutes a month.

## Run locally

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python -m event_trader sources   # no API cost
python -m event_trader scan
python -m event_trader brief
python -m pytest -q
```

## Roadmap

1. ~~MVP: event detection → exposure map → daily brief~~
2. Web search during exposure analysis (find who actually has plants in the flood zone), Kalshi/Polymarket odds, X accounts
3. Track record: log every call, score it against later prices
4. IBKR API: live prices, then a paper-trading account for the package
