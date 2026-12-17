# Jameda Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify Store API, the Actor package in this repository and real Actor runs.

## Product facts

- Actor: `benthepythondev/jameda-scraper` (id `eRXV88PrE1Vq87RT2`), page https://apify.com/benthepythondev/jameda-scraper
- Live title: "🩺 Jameda Scraper - German Doctor Leads & Contacts"
- Live stats at first check: 206 total runs, 5 total users, 0 monthly users, 0 ratings and 0 written reviews, 0 bookmarks. Categories: Lead generation, Other, Business.
- Default run options: build `latest`, timeout 3600 seconds, memory 4096 MB. The Actor package declares `minMemoryMbytes: 256`, so the starter sends `memory=1024` to keep the start event at one event.
- Input schema: `specialty` (string, prefill `zahnarzt`), `city` (string, prefill `berlin`), `district` (optional string), `startUrls` (array of strings), `fetchDetails` (boolean, default `true`), `maxResults` (integer 0 to 5000, default 50; 0 means unlimited), `delaySeconds` (number 1 to 10, default 2.0) and `proxyConfiguration` (object, default Apify residential proxy in DE). `required: []`.
- Output: listing rows carry `slug`, `url`, `name`, `title_prefix`, `specialty`, `sub_specialties`, `is_sponsored`, `review_count`, `scraped_at`, `search_specialty` and `search_city`. With `fetchDetails: true` each row is enriched with `practice_name`, `address`, `street`, `plz`, `city`, `district`, `phones`, `primary_phone`, `insurance_types`, `languages`, `website` and `opening_hours_text` when present on the profile.
- The deployed dataset overview schema shows `name`, `url`, `slug`, `specialty`, `is_sponsored`, `review_count`, `search_specialty` and `search_city`.
- Source behavior verified from `jameda-scraper/src/main.py`: builds `https://www.jameda.de/{specialty}/{city}[/{district}]`, warms up a `curl-cffi` Chrome TLS-impersonated session through the homepage, fetches listing pages with a Referer, parses `div.dp-doctor-card` cards, accepts `/profil/<slug>` and legacy `/<slug>/<specialty>/<city>` links, paginates up to 30 pages per start URL and pushes at most `maxResults` rows per start URL. A failed page fetch breaks that start URL loop and leaves earlier rows in the dataset; the run still finishes SUCCEEDED.

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.03 | $0.027 | $0.0255 | $0.024 | $0.0225 | $0.021 |

The Free plan price is $30.00 per 1,000 doctors. The Store page lists "from $24.00 / 1,000 doctors", which is the Gold plan rate; the Diamond plan rate is $21.00 per 1,000 doctors. The start event is charged once per GB of memory with a minimum of one event.

## Why this job changed the Actor first

On 2026-12-17 the live build `1.0.7` returned 0 rows for the default search: warm-up succeeded (194,707 bytes), but the Actor logged "No doctors on page 1; stopping". Two jameda markup changes caused it:

- Listing cards now link doctor profiles as `https://www.jameda.de/profil/<slug>` instead of `https://www.jameda.de/<slug>/<specialty>/<city>`. The old regex did not match the new link pattern, so every card was skipped.
- Profile pages replaced `[itemprop="streetAddress"]` and the old practice-name selector with `.profile-address-card__location` and `.profile-address-card__name`, wrapped the languages list in a sibling `<ul id="language">` below a `div` that holds the heading, moved insurance labels into a `[data-test-id="address-insurances-modal"]` modal (`Gesetzlich versichert`, `Privat versichert`, `Selbstzahler`) and listed opening hours as `.row` day/time pairs inside `section[id*="opening-hours"]`. The old detail parser also picked the page title as opening hours on a second profile because the cleanup check did not match "Zahnarzt in Berlin".

Live HTML probe on 2026-12-17 through an Apify German residential proxy returned a 538,021-byte listing page with 27 `div.dp-doctor-card` cards (23 unique slugs) and a 382,482-byte profile page at `https://www.jameda.de/profil/gerhard-olaf-wendler`; `https://www.jameda.de/zahnarzt/berlin?page=2` returned 487,393 bytes with the same card markup. The fix accepts both URL shapes, reads the current profile-address-card fields, drops masked phone prefixes, parses languages without the local-language hint and reads the opening-hours rows.

## Competitor comparison (Apify Store API, checked 2026-12-17)

The Store lists 21 jameda search results when searching "jameda"; the closest doctor-directory listings are below. All prices are Free-plan rates captured from the live Actor payloads.

| Actor | Pricing on Free | Users (total / 30d) | Runs | Rating | URL |
| --- | --- | --- | --- | --- | --- |
| Jameda Scraper [Just 💰$2] (blackfalcondata) | $0.0005 start, $0.002 per result ($2.00 per 1,000) | 9 / 4 | 689 | 0 from 0 | https://apify.com/blackfalcondata/jameda-scraper |
| Jameda Scraper (muhammetakkurtt) | $0.00005 start, $0.004 per result on Free | 14 / 1 | 897 | 0 from 0 | https://apify.com/muhammetakkurtt/jameda-scraper |
| Jameda Search Scraper (thescrappa) | $0.00005 start, $0.000375 per doctor result | 6 / 2 | 56935 | 0 from 0 | https://apify.com/thescrappa/jameda-search-scraper |
| Jameda Doctor Details Scraper (thescrappa) | $0.00005 start, $0.000375 per profile result | 3 / 0 | 178 | 0 from 0 | https://apify.com/thescrappa/jameda-doctor-details-scraper |
| Jameda Scraper (giovannibiancia) | $0.00005 start, $0.05 per doctor record, $0.0001 search page, $0.0001 API call, $0.001 slot address, $0.00005 HTML scrape | 54 / 0 | 963 | 0 from 0 | https://apify.com/giovannibiancia/Jameda |
| Jameda.de Scraper (unfenced-group) | $0.00005 start, $0.00289 per result | 13 / 1 | 353 | 0 from 0 | https://apify.com/unfenced-group/jameda-de-scraper |
| Jameda German Doctor Leads (ahmed_jasarevic) | $0.00005 start, $0.0015 per profile, $0.0001 per review | 2 / 0 | 73 | 0 from 0 | https://apify.com/ahmed_jasarevic/jameda-scraper |
| Jameda Doctor Extractor (kawsar) | $0.00899 per result on Free | 2 / 0 | 191 | 0 from 0 | https://apify.com/kawsar/jameda-doctor-extractor |
| Jameda Doctors Scraper (Cheap) (data_api) | $0.00699 per result on Free | 1 / 0 | 135 | 0 from 0 | https://apify.com/data_api/jameda-doctors-scraper-cheap |
| Jameda Scraper (studio-amba) | $0.01 start, $0.005 per result | 2 / 1 | 206 | 0 from 0 | https://apify.com/studio-amba/jameda-scraper |
| Doctoralia & ZnanyLekarz Scraper (trev0n) | Store title "$2/1k" | 129 / 24 | 1063 | 0 from 0 | https://apify.com/trev0n/doctoralia-scraper |
| Jameda Scraper (this Actor) | $0.00005 start, $0.03 per doctor on Free ($24.00 per 1,000 on Gold) | 5 / 0 | 206 after verification | 0 from 0 | https://apify.com/benthepythondev/jameda-scraper |

The Store is price-sensitive on this source (most jameda listings sit between $0.000375 and $0.009 per row), while this Actor is the $0.03 per doctor premium option with full profile enrichment. The starter makes the first paid run predictable with a computed Free-plan cap and shows the per-row cost before calling Apify; no price or plan change is proposed here.

## Customer voice

- Apify review on `scrapers_lat/doctoralia-scraper` (5/5, `gerald_o_cto`, 2026-06-27): "Works fast and is easily integrated in my workflow thanks" https://apify.com/scrapers_lat/doctoralia-scraper/reviews
- Apify review on `shahidirfan/WebMD-Doctor-Scraper` (5/5, `TangleCrest`, 2026-03-14): "Does what it says. Accurate doctor data, good coverage, reasonable pricing." https://apify.com/shahidirfan/WebMD-Doctor-Scraper/reviews
- The jameda listings checked in the Store API had no written reviews or ratings as of 2026-12-17 (the public text-reviews endpoint returned empty lists for blackfalcondata, muhammetakkurtt, giovannibiancia and thescrappa). The two quotes above are from adjacent doctor-directory listings and show what buyers call out: integration speed, accuracy, coverage and pricing clarity. The starter therefore states the exact fields, the detail-cost link and the real limits plainly.

## Verification runs

- Beta build `1.0.8` (`Mv0bJMmgI9Qmo39XA`), built from this branch with `apify push --force --build-tag beta`: SUCCEEDED. Previous latest build `1.0.7` (`V5xp3GGZeltFGlUce`) stayed untouched until the engine smoke-test and promote.
- Sample run `y3k2QqKv1U0Wjk1cV` (dataset `SCiW30jTx8FhxuR8J`), started 2026-12-17T09:39:50.484Z, finished 09:40:11.934Z, build `1.0.8`, SUCCEEDED: input `{"specialty":"zahnarzt","city":"berlin","fetchDetails":true,"maxResults":3,"delaySeconds":2,"proxyConfiguration":{"useApifyProxy":true,"apifyProxyGroups":["RESIDENTIAL"],"apifyProxyCountry":"DE"}}` returned 3 rows (Gerhard Olaf Wendler, Josef Luszpinski, Andreea Krauss) with practice name, address parts, `+49` phones, languages and insurance types. All 3 rows are in `examples/sample-output.json` with starter derived fields added. `usageTotalUsd` was `0.002932877055709561`.
- Before the parser fix, two runs on build `1.0.7` (`ZjTDX5ySHeCf8SSAJ` with `maxResults=2` and `pRonOiWiuShwdCNDB` with `maxResults=1`) finished SUCCEEDED with 0 rows and logged "No doctors on page 1; stopping", confirming the listing-card selector break rather than a proxy failure.
- Source checks after the fix on the saved listing and two profile pages: 23 unique doctors parsed from 27 cards, with practice name, street, postal code, city, district, `+49` phone, website, languages and insurance labels on both profiles; page 2 returned the same 23-card layout.

## Data rights and platform rules

- `https://www.jameda.de/robots.txt` returned HTTP 200 through a German residential proxy on 2026-12-17. It starts with `User-agent: *` and `Allow: /`, and disallows paths such as `/bewerten/`, `/termin-buchen/`, `/mein-jameda/`, `/plz-ort/`, `/ergebnisliste/` and `/login.php`. The Actor reads only listing and profile pages and does not log in, submit forms or open the disallowed paths.
- `https://www.jameda.de/nutzungsbedingungen` and `https://www.jameda.de/agb` answered HTTP 404 through the proxy on 2026-12-17; `https://www.jameda.de/datenschutz` (130,200 bytes) and `https://www.jameda.de/impressum` (86,861 bytes) returned HTTP 200. There is no public jameda API for this data.
- Doctor profile pages contain personal and professional contact data. Reuse for outreach falls under GDPR and current jameda terms; the README and SKILL state that email addresses, patient review text and star ratings are not scraped and that contact rows must not be used for spam or resold.
- The starter links only to Apify pages and jameda.de documentation pages; no external checkout, rival marketplace or paid placement appears.

## Why a starter for this Actor

- The Actor requires a specialty and city slug plus a German residential proxy configuration; a buyer who guesses the input shape or drops the proxy gets zero rows. The starter sets sensible defaults, validates slugs and `jameda.de` URLs, builds the residential proxy block for the user, and prints the exact request and worst-case charge before spending.
- The Actor output is wider than the raw card data and mixes card-only and detail-only fields. The starter adds lead flags (`has_details`, `has_phone`, `has_address`, `has_reviews`), duplicate detection by slug or canonical URL and run totals so a CSV can be filtered immediately.
- The starter is MIT-licensed, zero-dependency in Python and Node.js, and includes a `SKILL.md` so coding agents can discover the repository.

## Sources

- https://apify.com/benthepythondev/jameda-scraper
- https://apify.com/benthepythondev/jameda-scraper.md
- https://apify.com/benthepythondev/jameda-scraper/api/openapi
- https://api.apify.com/v2/acts/benthepythondev~jameda-scraper
- https://apify.com/blackfalcondata/jameda-scraper
- https://apify.com/muhammetakkurtt/jameda-scraper
- https://apify.com/thescrappa/jameda-search-scraper
- https://apify.com/thescrappa/jameda-doctor-details-scraper
- https://apify.com/giovannibiancia/Jameda
- https://apify.com/unfenced-group/jameda-de-scraper
- https://apify.com/ahmed_jasarevic/jameda-scraper
- https://apify.com/kawsar/jameda-doctor-extractor
- https://apify.com/data_api/jameda-doctors-scraper-cheap
- https://apify.com/studio-amba/jameda-scraper
- https://apify.com/trev0n/doctoralia-scraper
- https://apify.com/scrapers_lat/doctoralia-scraper/reviews
- https://apify.com/shahidirfan/WebMD-Doctor-Scraper/reviews
- https://www.jameda.de/robots.txt
- https://www.jameda.de/datenschutz
- https://www.jameda.de/impressum
