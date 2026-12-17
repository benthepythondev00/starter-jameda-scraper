#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the Jameda Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/jameda_cli.mjs
//   node node/jameda_cli.mjs --specialty zahnarzt --city berlin --max-results 3 --output doctors.json --csv doctors.csv
//   node node/jameda_cli.mjs --start-url "https://www.jameda.de/zahnarzt/berlin" --no-fetch-details
//   node node/jameda_cli.mjs --dry-run

import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const ACTOR_ID = "benthepythondev~jameda-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/jameda-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_SPECIALTY = "zahnarzt";
const DEFAULT_CITY = "berlin";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 5000;
const DEFAULT_DELAY_SECONDS = 2.0;
const MIN_DELAY_SECONDS = 1.0;
const MAX_DELAY_SECONDS = 10.0;
const DEFAULT_MEMORY_MB = 1024;
const MIN_MEMORY_MB = 256;
const MAX_MEMORY_MB = 1024;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.03;

const ACTOR_FIELDS = [
  "slug", "url", "name", "title_prefix", "specialty", "sub_specialties", "is_sponsored",
  "review_count", "scraped_at", "search_specialty", "search_city", "practice_name", "address",
  "street", "plz", "city", "district", "phones", "primary_phone", "insurance_types",
  "languages", "website", "opening_hours_text",
];

const DERIVED_FIELDS = [
  "has_details", "has_phone", "has_address", "has_reviews", "duplicate_doctor",
  "records_returned", "unique_doctors", "with_details", "with_phone", "with_address",
  "sponsored_rows", "duplicate_rows",
];

export const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

const SLUG_RE = /^[a-z0-9][a-z0-9-]*$/;
const INT_RE = /^[+-]?\d+$/;

function parseIntValue(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return null;
    return Math.trunc(value);
  }
  if (typeof value === "string") {
    const text = value.trim();
    if (INT_RE.test(text)) return Number.parseInt(text, 10);
  }
  return null;
}

function parseFloatValue(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  if (typeof value === "string") {
    const text = value.trim();
    if (!text) return null;
    const number = Number(text);
    return Number.isFinite(number) ? number : null;
  }
  return null;
}

function cleanSlug(value, label, defaultValue) {
  const text = String(value ?? "").trim().toLowerCase().replace(/^\/+|\/+$/g, "");
  if (!text) return defaultValue;
  if (!SLUG_RE.test(text)) {
    throw new Error(
      `${label} must be a lowercase slug such as '${defaultValue || "mitte"}' (letters, digits, hyphens)`,
    );
  }
  return text;
}

function cleanJamedaUrl(value) {
  const text = String(value ?? "").trim();
  if (!text) throw new Error("start URL must not be empty");
  let parsed;
  try {
    parsed = new URL(text);
  } catch {
    throw new Error(`start URL must be an http or https URL: '${value}'`);
  }
  if (!["http:", "https:"].includes(parsed.protocol)) {
    throw new Error(`start URL must be an http or https URL: '${value}'`);
  }
  const host = parsed.hostname.toLowerCase();
  if (!host || (host !== "jameda.de" && !host.endsWith(".jameda.de"))) {
    throw new Error(`start URL must be on jameda.de: '${value}'`);
  }
  return text;
}

export function buildInput({
  specialty = null,
  city = null,
  district = null,
  startUrls = null,
  fetchDetails = true,
  maxResults = DEFAULT_MAX_RESULTS,
  delaySeconds = DEFAULT_DELAY_SECONDS,
} = {}) {
  const rawUrls = Array.isArray(startUrls) ? startUrls : startUrls ? [startUrls] : [];
  const cleanedUrls = [];
  const seen = new Set();
  for (const item of rawUrls) {
    const url = cleanJamedaUrl(item);
    if (!seen.has(url)) {
      seen.add(url);
      cleanedUrls.push(url);
    }
  }
  const parsedMax = parseIntValue(maxResults);
  const maxInt = parsedMax === null ? DEFAULT_MAX_RESULTS : parsedMax;
  const clampedMax = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  const parsedDelay = parseFloatValue(delaySeconds);
  const delay = parsedDelay === null ? DEFAULT_DELAY_SECONDS : parsedDelay;
  const clampedDelay = Math.max(MIN_DELAY_SECONDS, Math.min(MAX_DELAY_SECONDS, delay));

  const payload = {};
  if (cleanedUrls.length) {
    payload.startUrls = cleanedUrls;
  } else {
    payload.specialty = cleanSlug(specialty, "specialty", DEFAULT_SPECIALTY);
    payload.city = cleanSlug(city, "city", DEFAULT_CITY);
    const districtSlug = cleanSlug(district, "district", "");
    if (districtSlug) payload.district = districtSlug;
  }
  payload.fetchDetails = Boolean(fetchDetails);
  payload.maxResults = clampedMax;
  payload.delaySeconds = clampedDelay;
  payload.proxyConfiguration = {
    useApifyProxy: true,
    apifyProxyGroups: ["RESIDENTIAL"],
    apifyProxyCountry: "DE",
  };
  return payload;
}

export function maxRows(actorInput) {
  const limit = parseIntValue(actorInput?.maxResults) ?? 0;
  const urls = actorInput?.startUrls ?? [];
  return Math.max(0, Math.min(MAX_RESULTS_LIMIT, limit)) * Math.max(1, urls.length);
}

export function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Math.round((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD) * 1e6) / 1e6;
}

export function buildRunUrl({
  maxChargeUsd = null,
  timeoutSecs = null,
  memoryMb = null,
  apiBase = API_BASE,
} = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) {
    params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  }
  if (timeoutSecs !== null && timeoutSecs !== undefined) {
    params.set("timeout", String(Math.trunc(timeoutSecs)));
  }
  if (memoryMb !== null && memoryMb !== undefined) {
    params.set("memory", String(Math.trunc(memoryMb)));
  }
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function hasValue(value) {
  if (value === null || value === undefined) return false;
  if (typeof value === "string") return value.trim().length > 0;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "object") return Object.keys(value).length > 0;
  return true;
}

export function doctorKey(row) {
  if (row === null || typeof row !== "object" || Array.isArray(row)) return null;
  if (typeof row.slug === "string" && row.slug.trim()) {
    return `slug:${row.slug.trim().toLowerCase()}`;
  }
  if (typeof row.url === "string" && row.url.trim()) {
    let parsed;
    try {
      parsed = new URL(row.url.trim());
    } catch {
      return null;
    }
    if (!parsed.protocol || !parsed.host) return null;
    const path = parsed.pathname.replace(/\/+$/, "").toLowerCase() || "/";
    return `url:${parsed.protocol.toLowerCase()}//${parsed.host.toLowerCase()}${path}`;
  }
  return null;
}

function rowFlags(row) {
  const reviewCount = parseIntValue(row.review_count);
  return {
    has_details: hasValue(row.practice_name) || hasValue(row.address) || hasValue(row.phones),
    has_phone: hasValue(row.primary_phone) || hasValue(row.phones),
    has_address: hasValue(row.address) || hasValue(row.street) || hasValue(row.plz),
    has_reviews: reviewCount !== null && reviewCount > 0,
  };
}

export function runStats(rows) {
  const keys = new Set();
  for (const row of rows) {
    const key = doctorKey(row);
    if (key) keys.add(key);
  }
  return {
    records_returned: rows.length,
    unique_doctors: keys.size,
    with_details: rows.filter((row) => row.has_details === true).length,
    with_phone: rows.filter((row) => row.has_phone === true).length,
    with_address: rows.filter((row) => row.has_address === true).length,
    sponsored_rows: rows.filter((row) => row.is_sponsored === true).length,
    duplicate_rows: rows.filter((row) => row.duplicate_doctor === true).length,
  };
}

export function normalizeRows(rows) {
  const normalized = [];
  const seen = new Set();
  for (const row of rows || []) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    const key = doctorKey(row);
    const duplicate = Boolean(key && seen.has(key));
    if (key) seen.add(key);
    normalized.push({ ...row, ...rowFlags(row), duplicate_doctor: duplicate });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

export function normalizeRow(row) {
  const rows = normalizeRows([row]);
  return rows.length ? rows[0] : null;
}

function csvValue(value) {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.map(String).join("; ");
  if (typeof value === "boolean") return value ? "true" : "false";
  const text = String(value);
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(row[column])).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

export function summarize(rows) {
  if (!rows.length) return "0 Jameda doctor rows returned";
  const stats = runStats(rows);
  let summary = `${stats.records_returned} Jameda doctor row(s) returned`;
  if (stats.duplicate_rows) summary += `, ${stats.duplicate_rows} duplicate doctor row(s)`;
  return summary;
}

export async function fetchRows(
  actorInput,
  token,
  { maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {},
) {
  const url = buildRunUrl({ maxChargeUsd, timeoutSecs, memoryMb });
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-jameda-scraper/1.0",
        "X-IE-Probe": "1",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

function parseArgs(argv) {
  const args = {
    specialty: null,
    city: null,
    district: null,
    startUrls: [],
    fetchDetails: true,
    maxResults: DEFAULT_MAX_RESULTS,
    delaySeconds: DEFAULT_DELAY_SECONDS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
    help: false,
  };
  const valueFlags = new Map([
    ["--specialty", "specialty"],
    ["--city", "city"],
    ["--district", "district"],
    ["--start-url", "startUrl"],
    ["--max-results", "maxResults"],
    ["--delay-seconds", "delaySeconds"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--no-fetch-details") {
      args.fetchDetails = false;
      continue;
    }
    if (item === "--help" || item === "-h") {
      args.help = true;
      continue;
    }
    if (!valueFlags.has(item)) throw new Error(`unknown option ${item}`);
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) throw new Error(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) throw new Error(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (["delaySeconds", "maxCharge"].includes(key)) {
      const num = Number(raw);
      if (!Number.isFinite(num)) throw new Error(`${item} requires a number`);
      args[key] = num;
    } else if (key === "startUrl") {
      args.startUrls.push(raw);
    } else {
      args[key] = raw;
    }
  }
  return args;
}

const HELP = `Fetch German doctor profiles with the Jameda Scraper Apify Actor.

Options:
  --specialty <slug>     Medical specialty slug (default ${DEFAULT_SPECIALTY})
  --city <slug>          German city slug (default ${DEFAULT_CITY})
  --district <slug>      Optional district slug
  --start-url <url>      Direct jameda.de listing URL; repeat for several (overrides specialty and city)
  --no-fetch-details     Skip profile visits and return listing-card fields only
  --max-results <n>      Maximum rows per search URL, 1-${MAX_RESULTS_LIMIT} (default ${DEFAULT_MAX_RESULTS})
  --delay-seconds <sec>  Polite delay between requests (${MIN_DELAY_SECONDS}-${MAX_DELAY_SECONDS}, default ${DEFAULT_DELAY_SECONDS})
  --max-charge <usd>     Apify maxTotalChargeUsd cap; defaults to the computed worst case
  --timeout <secs>       Apify run timeout
  --memory <mb>          Apify memory in MB (${MIN_MEMORY_MB}-${MAX_MEMORY_MB}, default ${DEFAULT_MEMORY_MB})
  --token <token>        Apify token (default APIFY_TOKEN environment variable)
  --output <file>        Write full JSON rows to a file
  --csv <file>           Write a flat CSV to a file
  --dry-run              Print the request without calling Apify

Actor page: ${PRODUCT_URL}
`;

export async function main(argv = process.argv.slice(2)) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  if (args.help) {
    console.log(HELP);
    return 0;
  }
  if (!Number.isFinite(args.memory) || args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    console.error(`Input error: --memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
    return 2;
  }
  let payload;
  try {
    payload = buildInput({
      specialty: args.specialty,
      city: args.city,
      district: args.district,
      startUrls: args.startUrls.length ? args.startUrls : null,
      fetchDetails: args.fetchDetails,
      maxResults: args.maxResults,
      delaySeconds: args.delaySeconds,
    });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl({ maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  if (args.dryRun) {
    console.log(JSON.stringify({
      url,
      input: payload,
      max_total_charge_usd: cap,
      estimated_max_charge_usd: computedCap,
    }, null, 2));
    return 0;
  }
  const token = args.token ?? process.env.APIFY_TOKEN ?? "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, {
      maxChargeUsd: cap,
      timeoutSecs: args.timeout,
      memoryMb: args.memory,
    });
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = normalizeRows(rows);
  if (args.output) writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  if (args.csvPath) writeCsv(normalized, args.csvPath);
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;
if (isMain) {
  main()
    .then((code) => {
      process.exitCode = code;
    })
    .catch((error) => {
      console.error(error.message);
      process.exitCode = 1;
    });
}
