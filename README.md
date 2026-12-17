# Jameda Scraper Starter: Python and Node.js CLI for German Doctor Leads and Practice Contacts

Fetch structured German doctor and practice profiles from jameda.de with the [Jameda Scraper Apify Actor](https://apify.com/benthepythondev/jameda-scraper) in one terminal command. Each row returns `slug`, `url`, `name`, `title_prefix`, `specialty`, `sub_specialties`, `is_sponsored`, `review_count`, `search_specialty`, `search_city` and `scraped_at`, plus detail fields `practice_name`, `address`, `street`, `plz`, `city`, `district`, `phones`, `primary_phone`, `insurance_types`, `languages`, `website` and `opening_hours_text`. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token; jameda.de needs no login or cookie from you because the Actor uses a German residential proxy.

The default input is `{"specialty": "zahnarzt", "city": "berlin", "fetchDetails": true, "maxResults": 3, "delaySeconds": 2.0, "proxyConfiguration": {"useApifyProxy": true, "apifyProxyGroups": ["RESIDENTIAL"], "apifyProxyCountry": "DE"}}`. On December 17, 2026 the live Actor run `y3k2QqKv1U0Wjk1cV` on build `1.0.8` returned 3 Berlin dentists with practice name, address, parsed `street`, `plz`, `city`, `district`, `+49` primary phone, languages, insurance types and opening hours. All 3 rows are in `examples/sample-output.json`.

Last verified: December 17, 2026 against live Actor `eRXV88PrE1Vq87RT2`, build `1.0.8`, run `y3k2QqKv1U0Wjk1cV` (3 rows, dataset `SCiW30jTx8FhxuR8J`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch 3 doctor rows from the default Berlin dentist search with Python:

```bash
python3 python/jameda_cli.py
```

4. Or run the same query with Node.js 18+:

```bash
node node/jameda_cli.mjs
```

5. Fetch 20 dentists in a district, save JSON and CSV, and skip profile visits:

```bash
python3 python/jameda_cli.py --specialty zahnarzt --city berlin --district mitte --max-results 20 --output doctors.json --csv doctors.csv
```

Both commands print a JSON array of doctor rows. Add `--output doctors.json` for the full JSON rows or `--csv doctors.csv` for a flat spreadsheet table. Pass `--no-fetch-details` when you only need listing-card fields (`name`, `specialty`, `review_count`, `url`).

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~jameda-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.09005&memory=1024" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-IE-Probe: 1" \
  -d '{"specialty":"zahnarzt","city":"berlin","fetchDetails":true,"maxResults":3,"delaySeconds":2,"proxyConfiguration":{"useApifyProxy":true,"apifyProxyGroups":["RESIDENTIAL"],"apifyProxyCountry":"DE"}}'
```

For `maxResults=20` use `maxTotalChargeUsd=0.60005`. For `maxResults=50` use `maxTotalChargeUsd=1.50005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/jameda_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--specialty`, `--city`, `--district`, repeatable `--start-url`, `--no-fetch-details`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/jameda_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap, dry-run output and CSV output |
| `examples/sample-input.json` | Ready input matching the live 3-row verification run |
| `examples/sample-output.json` | Three real rows from live run `y3k2QqKv1U0Wjk1cV` on December 17, 2026 (dataset `SCiW30jTx8FhxuR8J`), plus starter derived fields |
| `tests/test_starter.py` | Offline tests for input validation, cost caps, derived lead flags, dedupe keys, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, Store competitor listings, customer voice, jameda source behavior and data rights notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset overview schema copied from the deployed Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, default run options and sample run snapshot |
| `skills/jameda-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Specialty | `--specialty zahnarzt` | `--specialty zahnarzt` | Specialty slug as used on jameda.de, lowercase (`zahnarzt`, `hautarzt`, `orthopaede`, `frauenarzt`, `kinderarzt`, `augenarzt`, `hno-arzt`, `kardiologe`, `urologe`, `neurologe`, `psychotherapeut`, `allgemeinarzt`, `internist`). Default `zahnarzt`. |
| City | `--city berlin` | `--city berlin` | German city slug, lowercase (`berlin`, `muenchen`, `hamburg`, `koeln`, `frankfurt`). Default `berlin`. |
| District | `--district mitte` | `--district mitte` | Optional district slug within the city. |
| Start URL | `--start-url "https://www.jameda.de/zahnarzt/berlin"` | `--start-url "https://www.jameda.de/zahnarzt/berlin"` | Direct jameda.de listing URL; repeat for several. Overrides specialty, city and district. |
| Detail visits | `--no-fetch-details` | `--no-fetch-details` | Skip profile visits and return listing-card fields only. Details are on by default. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum rows per search URL, 1 to 5000 (default 3). |
| Delay | `--delay-seconds 2.0` | `--delay-seconds 2.0` | Polite delay between requests, 1 to 10 seconds (default 2.0). |
| Spending cap | `--max-charge 0.05` | `--max-charge 0.05` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from rows, URLs and memory. |
| Timeout | `--timeout 900` | `--timeout 900` | Apify run timeout in seconds. |
| Memory | `--memory 1024` | `--memory 1024` | Apify run memory in MB, 256 to 1024 (default 1024, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output doctors.json` | `--output doctors.json` | Write full rows to a file. |
| CSV file | `--csv doctors.csv` | `--csv doctors.csv` | Write the flat doctor table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/jameda_cli.py --dry-run

# Dermatologists in Hamburg, 50 rows, saved as JSON and CSV
python3 python/jameda_cli.py --specialty hautarzt --city hamburg --max-results 50 --output doctors.json --csv doctors.csv

# Direct listing URL with Node.js, listing-card fields only
node node/jameda_cli.mjs --start-url "https://www.jameda.de/zahnarzt/berlin" --no-fetch-details --max-results 20 --csv cards.csv

# Cap a larger run below the computed worst case
python3 python/jameda_cli.py --max-results 50 --max-charge 0.40
```

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `slug` | Doctor slug from the profile URL, for example `gerhard-olaf-wendler`. |
| `url` | Canonical profile URL, for example `https://www.jameda.de/profil/gerhard-olaf-wendler`. |
| `name` | Doctor name without the title prefix. |
| `title_prefix` | Academic or professional title prefix such as `Dr. med. dent.`, or `null`. |
| `specialty` | Main specialty label as shown on the card, for example `Zahnarzt` or `Zahnärztin`. |
| `sub_specialties` | Array of sub-specialty labels; empty array when none are listed. |
| `is_sponsored` | `true` when the card carries an `Anzeige` or `Sponsored` badge. |
| `review_count` | Number of patient reviews on the card, or `null`. Review text and star rating are not scraped. |
| `search_specialty` | Specialty slug from your input, or `null` when you pass `startUrls`. |
| `search_city` | City slug from your input, or `null` when you pass `startUrls`. |
| `scraped_at` | UTC timestamp when the Actor built the row. |

With `fetchDetails: true` each row also carries detail fields when the profile page provides them:

| Field | Meaning |
| --- | --- |
| `practice_name` | Practice or clinic name from the profile address card. |
| `address` | Full address line as shown on the profile. |
| `street`, `plz`, `city`, `district` | Parsed parts of the address, for example `Franz-Jacob-Straße 10`, `10369`, `Berlin`, `Bezirk Lichtenberg`. |
| `phones` | Up to five phone numbers as shown on the profile. |
| `primary_phone` | First phone normalized to international `+49` digits only. |
| `insurance_types` | Accepted insurance labels: `Gesetzliche Krankenkassen`, `Private Krankenkassen`, `Selbstzahler`, `BG`, `Beihilfe`. |
| `languages` | Spoken languages from the profile, without the local-language hint in parentheses. |
| `website` | External practice website or booking link when the profile links one. |
| `opening_hours_text` | Practice hours joined by day, for example `Montag 09:00 - 19:00; Dienstag 08:00 - 15:30`. |

The Actor stores the source values. The starter preserves every Actor field and adds derived lead flags and run totals:

| Field | Meaning |
| --- | --- |
| `has_details` | `true` when `practice_name`, `address` or `phones` is present. |
| `has_phone` | `true` when `primary_phone` or `phones` is present. |
| `has_address` | `true` when `address`, `street` or `plz` is present. |
| `has_reviews` | `true` when `review_count` is a positive integer. |
| `duplicate_doctor` | `true` when the same doctor slug or canonical profile URL already appeared in an earlier row. |
| `records_returned` | Number of rows in the result set. |
| `unique_doctors` | Count of distinct doctor keys in the result set. |
| `with_details`, `with_phone`, `with_address` | Rows with the matching lead flag true. |
| `sponsored_rows` | Rows with `is_sponsored: true`. |
| `duplicate_rows` | Rows flagged `duplicate_doctor: true`. |

The CSV column order is `slug, url, name, title_prefix, specialty, sub_specialties, is_sponsored, review_count, scraped_at, search_specialty, search_city, practice_name, address, street, plz, city, district, phones, primary_phone, insurance_types, languages, website, opening_hours_text, has_details, has_phone, has_address, has_reviews, duplicate_doctor, records_returned, unique_doctors, with_details, with_phone, with_address, sponsored_rows, duplicate_rows`. Lists are joined with `; ` and booleans written as `true` or `false`. JSON output keeps arrays and `null` so missing data is not confused with an empty string.

## Real output

This row came from live run `y3k2QqKv1U0Wjk1cV` on December 17, 2026 on build `1.0.8` with the default input, which returned 3 rows. `sample-output.json` keeps all three rows with starter derived fields.

```json
{
  "slug": "gerhard-olaf-wendler",
  "url": "https://www.jameda.de/profil/gerhard-olaf-wendler",
  "name": "Gerhard Olaf Wendler",
  "title_prefix": "Dr. med. dent.",
  "specialty": "Zahnarzt",
  "sub_specialties": ["Ästhetische Zahnmedizin", "Kieferorthopädie", "Parodontologie", "Endodontologie"],
  "is_sponsored": true,
  "review_count": 6,
  "practice_name": "MVZ Policum Berlin Fennpfuhl - Zahnmedizin",
  "address": "Franz-Jacob-Straße 10, Bezirk Lichtenberg, 10369 Berlin",
  "street": "Franz-Jacob-Straße 10",
  "plz": "10369",
  "city": "Berlin",
  "district": "Bezirk Lichtenberg",
  "primary_phone": "+493086204681171",
  "languages": ["Deutsch", "Russisch", "Englisch"],
  "insurance_types": ["Gesetzliche Krankenkassen", "Private Krankenkassen", "Selbstzahler"],
  "opening_hours_text": "Montag 09:00 - 19:00; Dienstag 08:00 - 15:30; Mittwoch 09:00 - 19:00; Donnerstag 08:00 - 15:30; Freitag 08:00 - 13:30",
  "search_specialty": "zahnarzt",
  "search_city": "berlin",
  "has_details": true,
  "has_phone": true,
  "has_address": true,
  "has_reviews": true,
  "duplicate_doctor": false,
  "records_returned": 3,
  "unique_doctors": 3,
  "with_details": 3,
  "with_phone": 3,
  "with_address": 3,
  "sponsored_rows": 3,
  "duplicate_rows": 0
}
```

Note the data quality limits plainly: the listing page shows only name, specialty, review count and sponsored badge, so keep `fetchDetails: true` for contact data. `review_count` is the review count, not a star rating; review text is not scraped. Values such as `is_sponsored`, specialties and insurance labels are jameda's own wording. Fields absent on a profile are omitted from JSON rows, so consumers should treat missing as unknown rather than false.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.03 | $0.027 | $0.0255 | $0.024 | $0.0225 | $0.021 |

The Free plan price is $30.00 per 1,000 doctors. The Store page lists "from $24.00 / 1,000 doctors", which is the Gold plan rate; the Diamond plan rate is $21.00 per 1,000 doctors. The start event is charged once per GB of memory, minimum one event.

The starter requests `memory=1024` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + startUrls * maxResults * $0.03` on the Free plan. For the default single search and `maxResults=3` the cap is `$0.09005`; for `maxResults=20` it is `$0.60005`; for `maxResults=50` it is `$1.50005`. The live 3-row run `y3k2QqKv1U0Wjk1cV` recorded `$0.00293` platform usage. The cap is a ceiling, not a fixed charge: Apify charges only for doctor rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor reads `specialty`, `city`, optional `district`, optional `startUrls`, `fetchDetails`, `maxResults` (0 to 5000, default 50; 0 means unlimited), `delaySeconds` (1 to 10, default 2.0) and a German residential `proxyConfiguration`. It builds `https://www.jameda.de/{specialty}/{city}[/{district}]`, warms up a `curl-cffi` Chrome TLS-impersonated session through the jameda.de homepage, fetches listing pages with a Referer and paginates up to 30 pages, parses `div.dp-doctor-card` cards, accepts both current `/profil/<slug>` and legacy `/<slug>/<specialty>/<city>` links, dedupes by slug within a page and pushes at most `maxResults` rows per start URL. With `fetchDetails: true` it waits `delaySeconds` between profile requests and enriches each row from the profile address card, languages list, insurance modal, phone block and opening-hours section.

The Actor does not log into jameda, submit the contact form, scrape email addresses or patient review text, read the client-side star rating, follow external websites, or store anything outside the run dataset. It does not guarantee a fixed number of rows: jameda pages can expose fewer cards than requested, and a rate-limited page stops pagination for that URL while rows already pushed stay in the dataset. Because jameda blocks datacenter and non-German IPs, the default input includes an Apify German residential proxy; removing it typically leads to zero rows or HTTP 403 warnings in the run log. Contact data is personal data; treat it as B2B data and handle outreach under GDPR and jameda's terms.

## Data rights and attribution

The Actor reads public jameda.de search and profile pages. jameda's [robots.txt](https://www.jameda.de/robots.txt) allows general crawling of search and profile pages while disallowing paths such as `/bewerten/`, `/termin-buchen/`, `/mein-jameda/` and `/plz-ort/`; the Actor only reads the listing and profile pages you request. Check the current jameda terms and robots rules, and your local privacy rules, before building a product on this data or republishing rows. Preserve `source` context (`search_specialty`, `search_city`, `scraped_at`) and `url` when reusing rows, do not use doctor contact data for spam, and do not present jameda wording as an independent credential check. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by jameda.de or Apify.

## Who is this for?

Medical software and B2B lead researchers building specialty and city practice lists, healthtech teams seeding provider directories, market analysts comparing practice density, insurance acceptance or language coverage across German cities, and data engineers who want a dated JSON or CSV snapshot without writing an Apify client by hand.

## FAQ

### What is the Jameda Scraper API?

It is an Apify Actor that returns German doctor and practice profiles from jameda.de as normalized JSON rows. Each row contains `slug`, `url`, `name`, `title_prefix`, `specialty`, `sub_specialties`, `is_sponsored`, `review_count` and your search context, plus address, phone, insurance, language and opening-hours fields when `fetchDetails` is on. You call it with a free Apify API token; jameda.de needs no account from you because the Actor uses a German residential proxy.

### How do I scrape doctors from jameda.de by specialty and city?

Set `specialty` (for example `zahnarzt`) and `city` (for example `berlin`), optionally `district`, and run. With Python: `python3 python/jameda_cli.py --specialty zahnarzt --city berlin --max-results 20`. The Actor builds `https://www.jameda.de/zahnarzt/berlin` and paginates until `maxResults` rows are saved or pages run out.

### How much does a run cost?

On the Free Apify plan each doctor costs $0.03 ($30.00 per 1,000 doctors) plus a $0.00005 Actor Start event per GB of memory. Higher plans pay from $0.021 per doctor ($21.00 per 1,000 on Diamond). The starter sends `memory=1024` so the start event is charged once. A default 3-row run caps at $0.09005; 20 rows cap at $0.60005; 50 rows cap at $1.50005. Use `--dry-run` to inspect the request before spending and `--max-charge` to cap it lower.

### Why is `fetchDetails` on by default, and when should I turn it off?

The listing card only has name, title prefix, specialty, sponsored badge, review count and URL. Address, phone, practice name, languages, insurance and opening hours exist only on the profile page, so keep `fetchDetails: true` for usable contact data. Turn it off with `--no-fetch-details` when you only need names and profile URLs to check result counts cheaply.

### Can I get doctor email addresses or patient reviews?

No email addresses: jameda hides email behind a contact form and does not publish addresses, so phone and practice address are the available contact channels. Review text and the star rating are not scraped; only `review_count` is returned. The Actor does not sign in, submit forms or bypass access controls.

### Can I pass direct jameda listing URLs instead of specialty and city?

Yes. Repeat `--start-url` with `https://www.jameda.de/<specialty>/<city>[/<district>]` URLs, for example `--start-url "https://www.jameda.de/hautarzt/hamburg"`. Direct URLs override `specialty`, `city` and `district`; the starter validates that each URL is on jameda.de and removes duplicates. In that mode `search_specialty` and `search_city` are `null`.

### What happens when a page is blocked or returns no doctors?

jameda is rate-limit strict. The Actor re-warms the session and retries on HTTP 403, backs off on HTTP 429 and 503, and stops paginating a start URL when a page yields no doctors. Rows already pushed stay in the dataset, and the run still finishes SUCCEEDED with whatever was collected, so a zero-row run means no listing cards were parsed rather than a hard failure. Keep `delaySeconds` at 2.0 or higher and keep the German residential proxy.

### Why does `is_sponsored` come back true for the first rows?

jameda places paid `Anzeige` cards at the top of search results. The Actor records that badge as `is_sponsored: true`; filter on `is_sponsored` or sort by `review_count` if you want organic results only. The badge wording is jameda's own and does not indicate review quality.

### Can I export the rows to CSV or run it on a schedule?

Yes. Pass `--csv doctors.csv` to either client; lists are joined with `; ` and booleans written as `true` or `false`. Schedule the Actor in Apify, call the documented Apify API endpoint from your own service, or wrap the Python and Node.js scripts in cron, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

### Is scraping jameda legal?

The Actor reads publicly listed doctor and practice profile pages. You are responsible for using the data lawfully and respecting jameda's terms, robots rules, GDPR and applicable privacy rules when you store or reuse contact data. Do not use the rows for spam or resell personal data. This project is independent and is not affiliated with or endorsed by jameda.de or Apify.

## Related links

- [Jameda Scraper on Apify Store](https://apify.com/benthepythondev/jameda-scraper)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/jameda-scraper/api/openapi)
- [Actor API documentation page](https://apify.com/benthepythondev/jameda-scraper.md)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [jameda.de](https://www.jameda.de/)
- [jameda.de robots.txt](https://www.jameda.de/robots.txt)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
