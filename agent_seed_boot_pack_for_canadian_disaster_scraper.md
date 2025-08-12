# Agent Seed — Boot Pack for Canadian Disaster Scraper

> Drop‑in starter metadata, configs, and operating policy so the agent can learn fast, scrape cheaply, and publish a clean dataset.

---

## 1) What this file is

This is the **practical add‑on** to the main whitepaper. Plug these templates, knobs, and heuristics into your agent to kickstart discovery, crawling, extraction, learning, and QA with a strong balance of **accuracy ↔ speed ↔ proxy cost**.

---

## 2) Environment & secrets (expected)

Create a `.env` with these keys (use your own values):

```
RUN_MODE=precision           # precision | explore | mixed
CPI_BASE_YEAR=2024
MAX_BROWSERS=6
PAGES_PER_BROWSER=3
PER_DOMAIN_CAP=2
REQUEST_MIN_DELAY_MS=1500
REQUEST_MAX_DELAY_MS=3500
NAV_TIMEOUT_MS=45000
PROXY_POOL=residential       # sticky sessions
PROXY_ROTATE_ON=403,429
PROXY_TTL_MIN=900            # seconds
BLOCK_RESOURCE_TYPES=img,media,font,stylesheet,websocket
HEADLESS=true
SAVE_HTML_SNAPSHOT=true
SAVE_PDF=true
RAW_BUCKET=s3://disasters-raw
WAREHOUSE_URL=postgres://user:pass@host:5432/disasters
```

**Notes**

- Turn `` on to cut bandwidth 50–80% on press sites.
- `RUN_MODE=precision` favors authoritative seeds; `explore` favors discovery; `mixed` runs both with budgets.

---

## 3) Seed bank (authoritative)

`seeds/sources.yaml`

```yaml
# Master list of trusted sources used to initialize events and link press items
catalogs:
  - id: cdd
    name: Canadian Disaster Database
    access: http
    priority: 10
    out: events
  - id: nrcan_quakes
    name: NRCan Earthquake Catalog
    access: http
    priority: 8
    out: events_aux
  - id: cnfdb
    name: Canadian National Fire Database
    access: http
    priority: 8
    out: fire_geo
  - id: flood_hist
    name: Historical Flood Events
    access: http
    priority: 7
    out: flood_geo
finance:
  - id: dfaa_site
    name: Disaster Financial Assistance Arrangements
    domain: canada.ca
    access: html
    priority: 9
press:
  - id: ibc_press
    name: Insurance Bureau of Canada — Media
    domain: ibc.ca
    access: html
    priority: 7
  - id: cbc_news
    name: CBC News — Local
    domain: cbc.ca
    access: html
    priority: 5
```

**How the agent uses this**

- Pull catalogs first → build/refresh `events`.
- For each event, generate press queries (see §5) and crawl high‑yield domains in priority order.

---

## 4) Hazard taxonomy & matching hints

`config/hazards.yaml`

```yaml
top:
  - wildfire
  - flood
  - storm
  - drought
  - earthquake
  - landslide
  - heatwave
  - hurricane
  - cold

subtypes:
  storm: [hail, wind, tornado, atmospheric_river, ice_storm]
  flood: [riverine, flash, coastal, rain_on_snow]
  wildfire: [interface, landscape]

matching:
  window_days: 7        # ± days around seed start/end
  province_weight: 0.4  # feature weights for matcher
  hazard_weight: 0.3
  date_weight: 0.2
  name_weight: 0.1
threshold_link: 0.65    # min similarity to attach press to event
```

---

## 5) Query templates (press discovery)

`config/queries.yaml`

```yaml
ibc:
  - 'site:ibc.ca "{province}" {year} (insured OR losses OR damage)'
  - 'site:ibc.ca {hazard} {year} {province}'
canada:
  - 'site:canada.ca (Disaster Financial Assistance OR DFAA) {province} {year}'
provincial:
  - 'site:gov.{prov_tld}.ca {hazard} {city} {year} (assistance OR damages OR evacuations)'
media:
  - 'site:cbc.ca {city} {hazard} {year} (injuries OR fatalities OR damage)'
```

The discovery agent fills `{hazard, province, city, year}` from seeds; low‑yield templates are auto‑demoted.

---

## 6) Domain policies (Puppeteer)

`manifests/domains.yaml`

```yaml
ibc.ca:
  per_domain_concurrency: 2
  delay_ms: [2000, 4000]
  resource_block: true
  extractors: [dom, pdf]
  selectors:
    article_title: 'article h1'
    money_blob: 'article'
    date_attr: 'time[datetime]'
  transforms:
    - money
    - hazard_from_text
    - provinces_from_text

canada.ca:
  per_domain_concurrency: 2
  delay_ms: [1500, 3500]
  resource_block: true
  selectors:
    money_blob: 'article'
    date_attr: 'time[datetime]'
    province_blob: 'article'
  transforms:
    - money
    - province_from_text
    - iso_date
```

**Resource blocking recipe (apply globally)**

- Abort `image`, `media`, `font`, `stylesheet`, `websocket`, third‑party trackers.
- Keep `document`, `xhr`, `fetch`.

---

## 7) Extractor primitives (regex + rules)

`config/extractors.json`

```json
{
  "money": "\\$\\s*[0-9][0-9\\.,]*(?:\\s*(million|billion))?",
  "casualties": "([0-9][0-9,]*)\\s+(fatalit(?:y|ies)|death|injur(?:y|ies))",
  "date_fallback": "(January|February|March|April|May|June|July|August|September|October|November|December)\\s+[0-9]{1,2},\\s+[0-9]{4}"
}
```

**Scalers**

- `million` → ×1,000,000; `billion` → ×1,000,000,000.
- When text says `over 100`, record `100` with `flag=at_least`.

---

## 8) Learning & auto‑repair policy

`config/learning.yaml`

```yaml
selectors:
  promote_threshold: 0.70
  demote_threshold: 0.30
  score_updates:
    success: +1.0
    partial: +0.3
    fail: -0.7
retry_ladder:
  - dom_primary
  - dom_alternates
  - reader_mode
  - html_snapshot
  - pdf_fetch
  - handoff_review
stopping_rules:
  no_numeric_yield: 10   # stop after 10 pages without any numeric extraction
  low_score_streak: 5    # demote path after 5 low-score attempts
```

---

## 9) Proxy & cost guardrails

`config/costs.yaml`

```yaml
bandwidth_goal_kb_per_page: 250
max_cost_per_hour_cad: 3.00
rotate_on: [403, 429]
sticky_ttl_sec: 900
byte_savers:
  - block_images
  - block_fonts
  - prefer_html_over_pdf
  - dedupe_urls_by_hash
```

**Heuristic:** if rolling **yield/page** (events updated with ≥1 numeric field) < **0.25** for 50 pages, reduce concurrency by 1 and switch to `precision` mode for the next 100 pages.

---

## 10) QA acceptance thresholds (publish gate)

`config/qa.yaml`

```yaml
rules:
  - name: date_order
    expr: start_date <= end_date
  - name: insured_vs_total
    expr: (insured is null) OR (total is null) OR (insured <= total)
  - name: geo_overlap
    expr: geom_intersects_provinces == true
  - name: dfaa_sum
    expr: abs(sum_dfaa_lines - stated_dfaa_total) <= 0.05 * stated_dfaa_total
coverage_targets:
  events_with_any_losses_pct: 0.60
  events_with_insured_losses_pct: 0.40
  events_with_dfaa_pct: 0.50
block_publish_if:
  - metric_drop_pct('events_total') > 0.20
  - metric_drop_pct('events_with_geo') > 0.25
```

---

## 11) Matching & dedup heuristics

- Link press → event if similarity ≥ `threshold_link` (see §4). Features: hazard match, ±7d date overlap, province overlap, name similarity.
- Dedup key: hash of `(hazard, start_date, provinces[], name_hint)`; collision suffix `-a`, `-b`.

---

## 12) File/folder layout

```
repo/
  .env
  seeds/
    sources.yaml
    seeds.csv
  config/
    hazards.yaml
    queries.yaml
    extractors.json
    learning.yaml
    costs.yaml
    qa.yaml
  manifests/
    domains.yaml
  workers/
    puppeteer_worker.ts
    pdf_extractor.py
  output/
    releases/
    logs/
```

---

## 13) Starter seeds.csv (example row)

```
event_id,hazard,start_date,end_date,provinces,cities,primary_source_url
seed-2013-ab-flood,flood,2013-06-19,2013-06-24,"AB","Calgary","<CDD URL here>"
```

---

## 14) Runbook (make targets)

```
make ingest:seeds       # load seeds.csv → state
make pull:catalogs      # CDD/NRCan/CNFDB/Flood → events
make crawl:press        # IBC / canada.ca / provincial / CBC
make normalize          # CPI deflation to base year
make qa                 # run QA gates in config/qa.yaml
make publish            # Postgres + Parquet snapshot
```

---

## 15) Puppeteer efficiency checklist

- **Interception**: abort images, fonts, media, trackers; only allow `document`, `xhr`, `fetch`.
- **Keep sessions sticky**: reuse proxy+cookies per domain.
- **Short navigations**: `waitUntil: 'domcontentloaded'`, not `networkidle2` for press pages.
- **Viewport**: small viewport (e.g., 800×600) to reduce layout cost.
- **PDF when needed**: prefer HTML; fetch PDF only if HTML lacks numeric signals.
- **Cache**: enable Chromium disk cache for same‑domain pagination.
- **Retries**: 2 fast retries (2s, 5s), then backoff (15s, 45s) per ladder in §8.

---

## 16) Telemetry to log per page

- domain, url\_hash, status, bytes, load\_ms, parse\_ms, blocked\_types
- selectors\_tried, selector\_id\_winner, confidence
- numeric\_fields\_found: [money, casualties, dfaa]
- matched\_event\_id, similarity\_score

---

## 17) Handoff to analysis agent (contract)

`/dataset/summary` payload after each batch:

```json
{
  "new_events": 27,
  "pct_with_geo": 0.82,
  "pct_with_losses": 0.61,
  "pct_with_dfaa": 0.48,
  "alerts": [
    {"type":"missing_insured_loss","event_id":"seed-2013-ab-flood"},
    {"type":"dfaa_sum_mismatch","event_id":"2020-ns-storm"}
  ]
}
```

Analysis agent responds with `actions` (new query hints, domains to prioritize, selectors to try), which are appended to `config/learning.yaml`.

---

## 18) Tuning policy (accuracy ↔ time ↔ cost)

- **Early epoch (cold start)**: run `precision` mode only; build clean selectors; keep concurrency moderate (≤8 pages total).
- **Mid epoch (stable)**: switch to `mixed`; allow 20–30% budget to exploration lane to discover insured‑loss figures.
- **Late epoch (diminishing returns)**: downshift to `precision`; stop when **yield/hour** flattens for 3 consecutive windows.
- **Guardrail**: never exceed `max_cost_per_hour_cad` from `config/costs.yaml`; if projected cost > budget, cut exploration first, then reduce concurrency.

---

## 19) Acceptance checklist (operator)

-

---

*End of boot pack.*

