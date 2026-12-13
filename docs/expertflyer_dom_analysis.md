# ExpertFlyer DOM Analysis (Feb 2026)

Captured from live exploration of expertflyer.com post-React migration.

## URL Structure

| Page | URL | Notes |
|------|-----|-------|
| Dashboard/Home | `/` | Landing page after login |
| Flight Availability | `/air/availability` | Main search for D-class |
| Awards & Upgrades | `/air/award-upgrade` | Award search |
| Quick Alert | `/alerts/create/quick-alert` | |
| Flight Timetables | `/air/time-table` | |
| Flight Status | `/air/status` | |
| Flight Details | `/air/details` | |
| Seat Map | `/air/seat-map` | |
| Fare Information | `/air/fare-information` | |
| Travel Information | `/air/travel-information` | |
| Saved Queries | `/saved-queries` | |
| Saved Alerts | `/alerts?type=AIR_AVAILABILITY&status=ACTIVE` | |

Old `.do` URLs (e.g., `/flightAvailability.do`) return 404.

## Authentication

- **Provider**: Auth0 at `auth.expertflyer.com`
- **Login URL**: `auth.expertflyer.com/login?state=...`
- **Session cookies**: `__session__0`, `__session__1` on `www.expertflyer.com` (JWE encrypted, ~24h expiry)
- **Auth0 cookies**: `auth0`, `auth0_compat` on `auth.expertflyer.com`
- **Login detection**: URL redirect from `auth.expertflyer.com` back to `www.expertflyer.com/`

## CSS Framework

**Tailwind CSS** — classes are semantic and stable across builds (NOT randomly hashed).

Examples:
- Input: `w-full p-1 border rounded text-base focus:outline-none focus:ring-2 border-gray-...`
- Nav link: `flex items-center px-4 py-3 whitespace-nowrap transition-colors`
- Sidebar: `flex justify-start px-2 py-1 text-base font-medium rounded-sm`
- Active sidebar: adds `bg-blue-100 text-b...` vs inactive `text-white bg-blue...`

## Flight Availability Search Form (`/air/availability`)

### Form Fields

| Field | Selector Strategy | Placeholder/Name | Notes |
|-------|------------------|-------------------|-------|
| Departing Airport | `input[placeholder='Where from?']` | "Where from?" | Autocomplete airport picker |
| Arriving Airport | `input[placeholder='Where to?']` | "Where to?" | Autocomplete airport picker |
| Connecting Airport | `input[placeholder='Search for airport']` | "Search for airport" | Optional, 2 inputs |
| Depart Date | `input[name='departureDate']` | "mm/dd/yy" | Date picker with time |
| Return Date | `input[name='returnDate']` | "mm/dd/yy" | Optional |
| Airline(s) | Text input with search | "Search..." | Dropdown with airline list |
| Alliance | Select dropdown | | |
| Booking Class(es) | Input with "Include Codeshares" checkbox | | Key for D-class |
| Only Show Class(es) | Checkbox | | Filter results to specific class |
| Connection Preference | Select dropdown | Default: "Any" | |
| Results View | Radio buttons | | "Show tabbed results by date" or "Show all dates on 1 screen" |
| Search button | `button` containing "Search" text | | |

### Selector Strategy (Priority Order)

1. **`placeholder` attribute** — most stable for inputs (e.g., `input[placeholder='Where from?']`)
2. **`name` attribute** — available for date fields (e.g., `input[name='departureDate']`)
3. **Text content** — for buttons/links (e.g., `button:has-text('Search')`)
4. **Tailwind classes** — stable across builds but long

### Total Input Elements on Page

- 17 input elements on Flight Availability page
- 94 buttons (most are cookie consent and nav)

## Awards & Upgrades Form (`/air/award-upgrade`)

Similar to Flight Availability with:
- Departing/Arriving Airport (same selectors)
- Connecting Airports (2 inputs)
- Depart Date / Return Date
- Airline (required)
- Connection Preference + Exclude Codeshares
- Results View radio

## Results Page (`/air/availability/results`)

Captured from LHR→HKG search with `classFilter=D` on 2026-02-08.

### URL Pattern

```
/air/availability/results?origin=LHR&destination=HKG&departureDateTime=2026-02-19T00%3A00&alliance=none&airLineCodes=&excludeCodeshares=false&classFilter=D&pcc=USA+%28Default%29&resultsDisplay=single
```

Key query params:
- `origin`, `destination` — IATA codes
- `departureDateTime` — ISO format `2026-02-19T00:00`
- `classFilter=D` — filters to only show D-class availability
- `resultsDisplay=single` — "Show all dates on 1 screen" mode
- `airLineCodes` — empty = all carriers; can filter to specific airline
- `excludeCodeshares` — `false` or `true`
- `pcc` — point of sale (e.g., `USA (Default)`)

### Page Layout

Header bar: "Flight Availability Results" with links:
- Refine Search | New Search | Filter Search Results | View Fares for LHR to HKG
- Query Name + Save Query
- "Departing LHR on 02/19/26 12:00 AM for HKG — Flying on booking class D"

### Results Table Structure

Single table: `<table class='w-full bg-white shadow-md rounded-lg overflow-hidden'>`

**Column headers**: Flight | Stops | Depart | Arrive | Aircraft | Frequency | Reliability | Available Classes | Actions

Each flight group is a `<tbody class='divide-y divide-gray-200 table-custom-hover-group'>` containing:

1. **Connection info row** (`<tr>` with no hover class):
   - Single cell with text like "0 Connections" or "1 Connection"

2. **Flight data row(s)** (`<tr class='hover:bg-sky-50 table-custom-hover-group'>`):
   - Each cell: `<td class='border px-1 xl:px-2 text-xs sm:text-sm ...'>`
   - For connecting flights, the 2nd leg row has additional classes: `bg-blue-50/20 border-l-4 border-l-blue-200`

### Cell Data per Flight Row

| Column | Content | Example |
|--------|---------|---------|
| Flight | Carrier + flight number | `CX 252` or `IB (BA) 3524` |
| Stops | Number | `0` |
| Depart | Airport + date/time | `LHR 02/19/26 11:00 AM` |
| Arrive | Airport + date/time | `HKG 02/20/26 7:40 AM` |
| Aircraft | IATA type code | `77W`, `351`, `359` |
| Frequency | Days of week | `Daily` or `Tu, Th, St` |
| Reliability | On-time % + avg delay | `85% / 20m` or `NA / NA` |
| Available Classes | Class + count | `D9`, `D5`, `D3` |
| Actions | Icons for alert/details/seat | (icon buttons) |

### D-Class Availability Format

The "Available Classes" column shows: **letter + digit** (e.g., `D9`)

Hover tooltip provides structured detail:
```
D:9
Fare Class: D
Cabin: Business
Seats: At least 9
```

Values observed:
- `D9` = "At least 9" seats (9 is the max displayed, means 9+)
- `D5` = "At least 5" seats
- `D3` = "At least 3" seats
- `D0` would mean zero seats (not observed in this search but expected)

### Codeshare Patterns

- **Direct flight**: `CX 252`
- **Codeshare (marketing carrier)**: `IB (BA) 3524` — IB marketing, BA operating
- **Codeshare (marketing carrier)**: `CX (BA) 7114` — CX marketing, BA operating
- Codeshares can show **different D-class counts** than the operating carrier's own listing (e.g., BA 31 = D5 but IB (BA) 3524 = D3 for the same physical flight)

### Connecting Flights

- Header row: text "1 Connection" (or "2 Connections" etc.)
- First leg: standard flight row
- Second leg: row with extra classes `bg-blue-50/20 border-l-4 border-l-blue-200`
- Each leg has its own D-class count

### Selector Strategy for Parsing

```python
# Main results table
table = page.locator("table.w-full.bg-white.shadow-md")

# All flight groups (each tbody = one flight option, possibly multi-leg)
groups = table.locator("tbody.divide-y.divide-gray-200")

# Flight data rows (skip connection header rows)
flight_rows = group.locator("tr.hover\\:bg-sky-50")

# Data cells within a row
cells = row.locator("td.border")

# Or extract full row text and parse:
# "CX 252 \t0\t LHR 02/19/26 11:00 AM \t HKG 02/20/26 7:40 AM \t 77W \t Daily 85% / 20m \t D9"
```

### Sample Data (LHR→HKG, 2026-02-19, D-class only)

| Flight | Stops | Depart | Arrive | Aircraft | Freq | Reliability | D |
|--------|-------|--------|--------|----------|------|-------------|---|
| CX 252 | 0 | LHR 11:00 AM | HKG 7:40 AM+1 | 77W | Daily | 85%/20m | D9 |
| CX 238 | 0 | LHR 4:50 PM | HKG 1:20 PM+1 | 351 | Daily | 86%/19m | D9 |
| CX 250 | 0 | LHR 5:50 PM | HKG 2:35 PM+1 | 77W | Daily | 92%/15m | D9 |
| BA 31 | 0 | LHR 5:55 PM | HKG 2:50 PM+1 | 351 | Tu,Th,St | 65%/30m | D5 |
| IB (BA) 3524 | 0 | LHR 5:55 PM | HKG 2:50 PM+1 | 351 | Tu,Th,St | 65%/30m | D3 |
| CX 256 | 0 | LHR 8:15 PM | HKG 4:55 PM+1 | 359 | Daily | 75%/23m | D9 |
| CX 254 | 0 | LHR 10:05 PM | HKG 6:45 PM+1 | 77W | Daily | 90%/120m | D9 |
| CX (BA) 7114 + CX 294 | 1 | LHR→BRU→HKG | via BRU | 319+359 | Th | NA | D9+D9 |
| LH (VL) 4205 + CX 300 | 1 | LHR→MUC→HKG | via MUC | 32N+359 | varies | NA | D9+D9 |

## Key Insights for Scraper

1. **Tailwind CSS is stable** — no randomly hashed class names like feared
2. **Placeholder-based selectors are the best strategy** — they're semantic and unlikely to change
3. **Auth0 means cookie-based auth is the right approach** — storing session via `storage_state` works
4. **The "Only Show Class(es)" field** can filter to D-class via `classFilter=D` URL param
5. **"Show all dates on 1 screen" radio** (`resultsDisplay=single`) avoids tab navigation
6. **Results URL is directly constructable** — no need to fill the form; navigate directly to `/air/availability/results?origin=...&classFilter=D&...`
6. **SPA navigation** means we navigate via links, not full page loads
7. **No data-testid attributes found** — Tailwind classes + placeholders + names are our selectors
