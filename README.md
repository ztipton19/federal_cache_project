# Federal Agency Web Analytics Cache System

**Assignment 9 — Information Systems**

A Python application that fetches, caches, and manages analytics data from the U.S. Digital Analytics Program (DAP) API for 21 federal government agencies. The system uses a SQLite database to track cached requests and stores API responses as local JSON files, only hitting the API when data is missing or older than 7 days.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Caching Logic](#caching-logic)
- [Available Reports](#available-reports)
- [Supported Agencies](#supported-agencies)
- [Setup & Requirements](#setup--requirements)
- [How to Run](#how-to-run)
- [Menu Options](#menu-options)
- [How It Works — Walkthrough](#how-it-works--walkthrough)
- [Error Handling](#error-handling)
- [API Reference](#api-reference)
- [Assignment Context](#assignment-context)

---

## Project Overview

Built for the fictional non-profit **Citizen Watch**, this system solves a real problem in government data analysis: analysts frequently request the same historical data from the DAP API for trend analysis, peer reviews, and quarterly transparency reports. Without caching, every request takes 2–3 seconds and counts against rate limits. This application stores API responses locally after the first fetch and serves them from disk on subsequent requests — only re-fetching when the cached data is more than 7 days old.

---

## Architecture

```
┌─────────────┐     ┌───────────────┐     ┌──────────────────┐
│   main.py   │────▶│ cache_logic.py│────▶│   api_utils.py   │
│  (UI/Menu)  │     │ (CacheManager)│     │ (HTTP + JSON I/O)│
└─────────────┘     └───────┬───────┘     └──────────────────┘
                            │
                            ▼
                    ┌───────────────┐     ┌──────────────────┐
                    │  db_utils.py  │────▶│federal_analytics │
                    │  (DB queries) │     │     .db          │
                    └───────────────┘     └──────────────────┘
                            │
                            ▼
                    ┌───────────────┐
                    │  db_setup.py  │  (one-time schema creation)
                    └───────────────┘
```

| Module | Responsibility |
|---|---|
| `main.py` | Entry point. Menu loop, user input, orchestrates single-agency and all-agency fetches. |
| `cache_logic.py` | `CacheManager` class. Contains the three-state caching decision: MISS → STALE → HIT. |
| `api_utils.py` | Builds the DAP API URL, makes HTTP GET requests, saves/loads JSON cache files. |
| `db_utils.py` | All SQLite operations: agency lookups, cache entry CRUD, stale-entry queries, access-count tracking. |
| `db_setup.py` | One-time script that creates the `agencies` and `requests_cache` tables and populates the 21 agencies. |

---

## Project Structure

```
federal_cache_project/
├── main.py                  # Application entry point and menu
├── cache_logic.py           # CacheManager — core caching logic
├── api_utils.py             # API requests and JSON file I/O
├── db_utils.py              # SQLite query functions
├── db_setup.py              # Database initialization script
├── federal_analytics.db     # SQLite database (agencies + cache records)
├── cache_files/             # Directory for cached JSON responses
├── .gitignore               # Excludes .db files, cache_files/, venvs, etc.
├── Assignment 9.pdf         # Original assignment prompt
└── README.md                # This file
```

> **Note:** The `.gitignore` excludes `*.db` and `cache_files/` by design. If you clone this repo fresh, run `db_setup.py` once to recreate the database before starting the application.

---

## Database Schema

The SQLite database (`federal_analytics.db`) contains two tables.

### `agencies`

Stores the 21 federal agencies that the DAP API supports. Populated once by `db_setup.py`.

| Column | Type | Notes |
|---|---|---|
| `agency_id` | INTEGER | Primary key, auto-increment |
| `agency_name` | TEXT | API-formatted identifier (e.g., `defense`, `nasa`). Unique. |
| `description` | TEXT | Human-readable name (e.g., "Department of Defense") |

### `requests_cache`

Tracks every report that has been fetched and cached locally.

| Column | Type | Notes |
|---|---|---|
| `request_id` | INTEGER | Primary key, auto-increment |
| `agency_id` | INTEGER | Foreign key → `agencies.agency_id` |
| `report_name` | TEXT | The DAP report type (e.g., `download`, `traffic-source`) |
| `report_date` | TEXT | Report date in `YYYY-MM-DD` format |
| `cache_filename` | TEXT | Name of the JSON file on disk |
| `fetched_at` | TEXT | ISO-format timestamp of when data was last fetched from the API |
| `times_accessed` | INTEGER | Running count of how many times this entry was served from cache. Defaults to 0. |

**Constraints:**
- `UNIQUE(agency_id, report_name, report_date)` — prevents duplicate cache entries for the same request.
- Three indexes are created at setup: on `agency_name`, on the cache lookup triple `(agency_id, report_name, report_date)`, and on `fetched_at` for staleness checks.

---

## Caching Logic

`CacheManager.get_report()` in [`cache_logic.py`](cache_logic.py) implements a three-state decision for every request:

```
Request (agency + report + date)
        │
        ▼
  Lookup in requests_cache
        │
   ┌────┴────────────┐
   │                 │
  None          Entry found
   │                 │
   ▼                 ▼
 MISS        Check age (fetched_at)
   │                 │
   │          ┌──────┴──────┐
   │          │             │
   │        > 7 days     ≤ 7 days
   │          │             │
   │          ▼             ▼
   │        STALE         HIT
   │          │             │
   ▼          ▼             ▼
 Fetch     Re-fetch     Load from
 from API  from API     local file
   │          │             │
   ▼          ▼             ▼
 Save JSON  Overwrite    Increment
 Insert DB  Update DB    times_accessed
```

| State | What happens | DB action |
|---|---|---|
| **MISS** | No record exists. Calls the API, saves the JSON file, inserts a new row. | `INSERT` |
| **STALE** | Record exists but `fetched_at` is more than 7 days ago (604,800 seconds). Re-fetches from the API and overwrites the existing file. | `UPDATE` (filename + timestamp) |
| **HIT** | Record exists and is fresh. Loads the JSON from disk — no API call made. | `UPDATE` (times_accessed + 1) |

The staleness threshold is computed in seconds in [`cache_logic.py:71`](cache_logic.py#L71):

```python
is_stale = age_seconds > 7 * 24 * 60 * 60
```

---

## Available Reports

The application supports 15 DAP report types, selectable via an on-screen menu:

| # | Report Name | Description |
|---|---|---|
| 1 | `download` | Count of download events |
| 2 | `traffic-source` | Visitors by traffic source |
| 3 | `device-model` | Visitors by device model |
| 4 | `domain` | Visitors by domain |
| 5 | `site` | Visitors by hostname |
| 6 | `second-level-domain` | Visitors by second-level domain |
| 7 | `language` | Visitors by language code |
| 8 | `os-browser` | Visitors by OS + browser combination |
| 9 | `windows-browser` | Visitors by Windows version + browser |
| 10 | `browser` | Visitors broken down by browser |
| 11 | `windows-ie` | Windows + Internet Explorer versions (API v1.1 only) |
| 12 | `os` | Visitors for each operating system |
| 13 | `windows` | Visitors by Windows version |
| 14 | `ie` | Counts for each Internet Explorer version (API v1.1 only) |
| 15 | `device` | Visitors by device type (desktop / mobile / tablet) |

---

## Supported Agencies

The database is pre-loaded with these 21 federal agencies (the same set exposed by the DAP API):

| Agency Name (API key) | Description |
|---|---|
| `agency-international-development` | U.S. Agency for International Development |
| `agriculture` | Department of Agriculture |
| `commerce` | Department of Commerce |
| `defense` | Department of Defense |
| `education` | Department of Education |
| `energy` | Department of Energy |
| `environmental-protection-agency` | Environmental Protection Agency |
| `health-human-services` | Department of Health and Human Services |
| `homeland-security` | Department of Homeland Security |
| `housing-urban-development` | Department of Housing and Urban Development |
| `interior` | Department of the Interior |
| `justice` | Department of Justice |
| `labor` | Department of Labor |
| `national-aeronautics-space-administration` | National Aeronautics and Space Administration |
| `national-science-foundation` | National Science Foundation |
| `small-business-administration` | Small Business Administration |
| `social-security-administration` | Social Security Administration |
| `state` | Department of State |
| `transportation` | Department of Transportation |
| `treasury` | Department of the Treasury |
| `veterans-affairs` | Department of Veterans Affairs |

---

## Setup & Requirements

### Python

Python 3.7 or later (uses f-strings and `datetime.fromisoformat`).

### Dependencies

The only external package is `requests`. Install it with:

```bash
pip install requests
```

### Database Initialization

If `federal_analytics.db` does not exist (e.g., after a fresh clone — it is in `.gitignore`), recreate it:

```bash
python db_setup.py
```

This creates both tables, inserts the 21 agencies, and builds all three indexes. It is safe to run more than once (`CREATE TABLE IF NOT EXISTS`).

### API Key

The application requires a valid DAP API key. The key is set in [`main.py:59`](main.py#L59). To generate your own:

1. Visit [https://open.gsa.gov/api/dap/](https://open.gsa.gov/api/dap/)
2. Sign up with a `.edu` email address
3. Use the rationale: "Educational and learning"

---

## How to Run

```bash
python main.py
```

You will see the main menu:

```
======================================
      Federal Analytics Application
======================================

Main Menu:
1. Fetch report for ONE agency
2. Fetch report for ALL agencies
3. Exit
```

---

## Menu Options

### 1 — Fetch report for one agency

1. Displays all 21 agencies with their IDs.
2. Prompts you to enter an agency ID.
3. Shows the list of 15 report types; prompts you to pick one.
4. Prompts for a date in `YYYY-MM-DD` format.
5. Passes the request through `CacheManager`. You will see one of:
   - `Cache MISS` — data fetched from the API and saved.
   - `Cache HIT` — data loaded from the local JSON file.
   - `Cache STALE` — data re-fetched and the file overwritten.

### 2 — Fetch report for all agencies

1. Shows the report-type menu; prompts for a date.
2. Iterates through all 21 agencies sequentially.
3. Applies the same caching logic for each one — agencies already cached within 7 days will be served from disk; others will hit the API.
4. Prints a per-agency status line as it goes.

### 3 — Exit

Ends the program.

---

## How It Works — Walkthrough

A typical session fetching the `download` report for the Department of Defense on a given date:

**First run (nothing cached):**
```
Cache MISS: No entry found for this agency/report/date.
Requesting data from API:
https://api.gsa.gov/analytics/dap/v2/agencies/defense/reports/download/data?date=2025-10-24&api_key=...
API Connection Successful!
JSON data saved to cache_defense_download_2025-10-24.json
Inserted cache entry for agency_id=4, report='download', date='2025-10-24'.
Cache MISS handled successfully. Returning fresh data.
```

**Second run (same day):**
```
Cache entry found. Checking freshness...
Cache HIT: Entry is fresh. Loading JSON file...
Successfully loaded JSON from cache_defense_download_2025-10-24.json
Incremented times_accessed for request_id=1.
Returning cached data.
```

**Run after 7+ days:**
```
Cache entry found. Checking freshness...
Cache entry is STALE. Refreshing...
API Connection Successful!
JSON data saved to cache_defense_download_2025-10-24.json
Updated cache entry 1 with the new file: cache_defense_download_2025-10-24.json
STALE entry refreshed successfully.
```

---

## Error Handling

The application handles errors gracefully at multiple layers and continues running when possible:

| Error Type | Where Handled | Behavior |
|---|---|---|
| Invalid agency ID input (non-numeric) | [`main.py:92`](main.py#L92) | Prints message, returns to menu |
| Agency ID not in database | [`main.py:97`](main.py#L97) | Prints "Agency not found", returns to menu |
| Invalid report selection | [`main.py:104`](main.py#L104) | Prints message, returns to menu |
| API network / HTTP errors | [`api_utils.py:31`](api_utils.py#L31) | Catches `RequestException`, returns `None` |
| Invalid JSON from API | [`api_utils.py:34`](api_utils.py#L34) | Catches `JSONDecodeError`, returns `None` |
| JSON file write failure | [`api_utils.py:53`](api_utils.py#L53) | Catches generic exception, returns `False` |
| Cached JSON file missing or corrupt | [`api_utils.py:70–76`](api_utils.py#L70-L76) | Separate handling for `FileNotFoundError`, `JSONDecodeError`, and other exceptions |
| SQLite connection failure | [`db_utils.py:13`](db_utils.py#L13) | Returns `None` or `[]` depending on context; callers check before proceeding |
| SQLite write errors (insert/update) | [`db_utils.py:133`](db_utils.py#L133) | Catches `sqlite3.Error`, returns `False` |
| Unexpected errors in cache workflow | [`cache_logic.py:119`](cache_logic.py#L119) | Top-level `except` block catches anything else, prints the error, returns `None` |

---

## API Reference

The application talks to the **U.S. Digital Analytics Program (DAP)** API, version 2.

**Base URL:** `https://api.gsa.gov/analytics/dap/v2`

**Endpoint pattern used:**

```
GET /agencies/{agency_name}/reports/{report_name}/data?date={YYYY-MM-DD}&api_key={key}
```

Full example:

```
https://api.gsa.gov/analytics/dap/v2/agencies/defense/reports/download/data?date=2025-10-24&api_key=YOUR_KEY
```

All requests use a 30-second timeout (`api_utils.py:22`).

Official documentation: [https://open.gsa.gov/api/dap/](https://open.gsa.gov/api/dap/)

---

## Assignment Context

This project was built for **Assignment 9** in an Information Systems course. The scenario frames the work around **Citizen Watch**, a government-transparency non-profit that publishes quarterly digital-engagement reports. The caching system directly supports four use cases defined in the assignment:

1. **Emergency Response Monitoring** — quickly compare current traffic to cached historical baselines for agencies like FEMA or CDC during disasters.
2. **Digital Accessibility Advocacy** — analyze traffic patterns across agencies to identify websites that may need additional resources.
3. **Policy Impact Analysis** — track how public information-seeking changes after major legislation by comparing traffic before and after, without re-fetching old data.
4. **Quarterly Transparency Reports** — pull the same report types across 15+ agencies; caching makes repeated revisions and peer reviews fast and rate-limit-friendly.

### Grading Rubric (10 points)

| Category | Points |
|---|---|
| Database Integration | 2.5 |
| API Integration & Caching Logic | 3.0 |
| Required Functionality | 2.5 |
| Error Handling | 1.0 |
| Code Quality | 1.0 |
