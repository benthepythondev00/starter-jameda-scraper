---
name: jameda-scraper-starter
description: Fetch German doctor and medical practice profiles from jameda.de with the Jameda Scraper Apify Actor. Returns JSON rows with slug, profile URL, name, title prefix, specialty, sub-specialties, sponsored flag, review count, search context, practice name, address parts, phones, +49 primary phone, insurance types, languages, website and opening hours, plus derived lead flags and run totals. Use for German medical lead lists, healthtech provider databases, practice density research and CSV workflows in Python or Node.js. No jameda login or API key needed.
---

# Jameda Scraper Starter

## What this skill does

This skill runs the public [Jameda Scraper Apify Actor](https://apify.com/benthepythondev/jameda-scraper) and returns German doctor and practice profiles from jameda.de as structured JSON. Each row carries `slug`, `url`, `name`, `title_prefix`, `specialty`, `sub_specialties`, `is_sponsored`, `review_count`, `search_specialty`, `search_city` and `scraped_at`. With `fetchDetails: true` (the default) each row also carries `practice_name`, `address`, `street`, `plz`, `city`, `district`, `phones`, `primary_phone`, `insurance_types`, `languages`, `website` and `opening_hours_text` when the profile lists them. The starter adds `has_details`, `has_phone`, `has_address`, `has_reviews`, `duplicate_doctor`, `records_returned`, `unique_doctors`, `with_details`, `with_phone`, `with_address`, `sponsored_rows` and `duplicate_rows`. Only a free Apify token is needed; the Actor uses an Apify German residential proxy by default because jameda blocks datacenter and non-German IPs.

Use it when a task asks for German doctor or practice lists by specialty and city, medical B2B lead data with phone and address, insurance acceptance or language coverage across practices, or a dated JSON/CSV snapshot of jameda search results. The Actor paginates up to 30 listing pages per start URL, reads `div.dp-doctor-card` cards, accepts current `/profil/<slug>` and legacy `/<slug>/<specialty>/<city>` profile links, and optionally visits each profile for details. It does not log in, submit contact forms, scrape email addresses, scrape patient review text, read the client-side star rating, paginate beyond 30 pages or filter server-side.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/jameda_cli.py --specialty zahnarzt --city berlin --max-results 3 --output doctors.json --csv doctors.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~jameda-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.09005&memory=1024" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-IE-Probe: 1" \
  -d '{"specialty":"zahnarzt","city":"berlin","fetchDetails":true,"maxResults":3,"delaySeconds":2,"proxyConfiguration":{"useApifyProxy":true,"apifyProxyGroups":["RESIDENTIAL"],"apifyProxyCountry":"DE"}}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/jameda_cli.mjs --specialty hautarzt --city hamburg --max-results 20 --output doctors.json --csv doctors.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `specialty` | string | Specialty slug, lowercase, for example `zahnarzt`, `hautarzt`, `orthopaede`, `frauenarzt`, `kinderarzt`, `augenarzt`, `hno-arzt`, `kardiologe`, `urologe`, `neurologe`, `psychotherapeut`, `allgemeinarzt`, `internist`. Prefill `zahnarzt`; starter default `zahnarzt`. |
| `city` | string | German city slug, lowercase, for example `berlin`, `muenchen`, `hamburg`, `koeln`, `frankfurt`. Prefill `berlin`; starter default `berlin`. |
| `district` | string | Optional district slug within the city, for example `mitte`. |
| `startUrls` | array of strings | Direct jameda.de listing URLs; overrides specialty, city and district. Repeat `--start-url` in the CLI for several. |
| `fetchDetails` | boolean | Visit each profile for address, phones, insurance, languages, website and opening hours. Default and prefill `true`; turn off with `--no-fetch-details`. |
| `maxResults` | integer | Maximum rows per search URL, 0 to 5000 (0 means unlimited). Actor schema default 50; starter default 3. |
| `delaySeconds` | number | Polite delay between requests, 1 to 10 (default 2.0). |
| `proxyConfiguration` | object | Default and recommended `{"useApifyProxy": true, "apifyProxyGroups": ["RESIDENTIAL"], "apifyProxyCountry": "DE"}`. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (256 to 1024 MB, default 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `slug` | Doctor slug from the profile URL, for example `gerhard-olaf-wendler`. |
| `url` | Canonical profile URL, for example `https://www.jameda.de/profil/gerhard-olaf-wendler`. |
| `name` | Doctor name without title prefix. |
| `title_prefix` | Title prefix such as `Dr. med. dent.`, or `null`. |
| `specialty` | Main specialty label as shown on the card, for example `Zahnarzt` or `Zahnärztin`. |
| `sub_specialties` | Array of sub-specialty labels, empty array when none. |
| `is_sponsored` | `true` when the card carries an `Anzeige` or `Sponsored` badge. |
| `review_count` | Review count from the card, or `null`. |
| `search_specialty`, `search_city` | Search context from input, or `null` when `startUrls` is used. |
| `scraped_at` | UTC timestamp when the Actor built the row. |
| `practice_name` | Practice or clinic name from the profile address card. |
| `address`, `street`, `plz`, `city`, `district` | Full address and parsed parts. |
| `phones`, `primary_phone` | Up to five listed phone numbers and the first normalized to `+49` digits. |
| `insurance_types` | Accepted insurance labels: `Gesetzliche Krankenkassen`, `Private Krankenkassen`, `Selbstzahler`, `BG`, `Beihilfe`. |
| `languages` | Spoken languages without the local-language hint in parentheses. |
| `website` | External practice website or booking link when present. |
| `opening_hours_text` | Days with hours joined by `; `, for example `Montag 09:00 - 19:00; Dienstag 08:00 - 15:30`. |

Starter derived fields:

| Field | Meaning |
| --- | --- |
| `has_details` | `true` when `practice_name`, `address` or `phones` is present. |
| `has_phone` | `true` when `primary_phone` or `phones` is present. |
| `has_address` | `true` when `address`, `street` or `plz` is present. |
| `has_reviews` | `true` when `review_count` is a positive integer. |
| `duplicate_doctor` | `true` when the same doctor key appeared in an earlier row of the result set. |
| `records_returned`, `unique_doctors` | Row count and distinct doctor keys. |
| `with_details`, `with_phone`, `with_address` | Rows with the matching lead flag true. |
| `sponsored_rows`, `duplicate_rows` | Sponsored rows and duplicate-flagged rows. |

## Cost rule

The Free Apify plan charges $0.03 per doctor ($30.00 per 1,000 doctors) plus a $0.00005 Actor Start event per GB of memory, minimum one event. Gold plans pay $0.024 per doctor ($24.00 per 1,000 from the Store page) and $0.00004 per start event; Diamond is $0.021 per doctor. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + startUrls * maxResults * $0.03`, sets `memory=1024` so the start event is charged once, and prints the request with `--dry-run` before spending. Default single search with `maxResults=3` caps at `$0.09005`; `maxResults=20` caps at `$0.60005`; `maxResults=50` caps at `$1.50005`. Apify charges only for doctor rows actually saved.

## Limits and data quirks

The listing card shows only name, title prefix, specialty, sub-specialties, sponsored badge, review count and profile URL; address, phones, languages, insurance and opening hours exist only on the profile page. Fields absent on a profile are omitted from JSON rows, so missing means unknown rather than false. The Actor re-warms its `curl-cffi` session and retries on HTTP 403, backs off on HTTP 429 and 503, and stops paginating a start URL when a page yields no doctors; rows already pushed stay in the dataset and the run still finishes SUCCEEDED. Keep `delaySeconds` at 2.0 or higher and keep the German residential proxy or expect blocks and zero rows. Email addresses, patient review text and the client-side star rating are not returned.

## Data rights

The Actor reads public jameda.de listing and profile pages. jameda's `https://www.jameda.de/robots.txt` allows general crawling while disallowing paths such as `/bewerten/`, `/termin-buchen/`, `/mein-jameda/` and `/plz-ort/`; the Actor only requests listing and profile pages you supply or that the search builds. Doctor contact data is personal data: handle outreach under GDPR and the current jameda terms before reuse, and do not use rows for spam or resell personal data. Preserve `url`, `search_specialty`, `search_city` and `scraped_at` when republishing. This is an independent MIT-licensed starter, not an official jameda.de or Apify product.

## Files

- `python/jameda_cli.py` and `node/jameda_cli.mjs`: zero-dependency CLIs with `--specialty`, `--city`, `--district`, repeatable `--start-url`, `--no-fetch-details`, `--max-results`, `--delay-seconds`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `y3k2QqKv1U0Wjk1cV`
- `docs/starter-research.md`: live pricing, Store competitor listings, customer voice, jameda source behavior and data rights notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
