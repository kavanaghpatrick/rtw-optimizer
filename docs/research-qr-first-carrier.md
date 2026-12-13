---
spec: qr-first-carrier-restriction
phase: research
created: 2026-02-16
updated: 2026-12-13
---

# Research: Qatar Airways as the first carrier on a oneworld Explorer

## Verdict

"QR cannot be the first carrier" is **not a fare rule**. The oneworld Explorer Rule 3015 filing dated 27 FEB 2026 has no such provision. It names QR as an eligible carrier (Rule 3015 0, 9) and lists QR as permitted ticket stock (Rule 3015 15).

It **is a documented practical booking constraint** of oneworld.com's own booking tool. oneworld's Round The World page (first-party, read on 13 Dec 2026) says, in its FAQ under "Where Can I Fly With Round The World?":

> "Currently, it is not possible to begin your itinerary through Doha Hamad International Airport (DOH) through oneworld member Qatar Airways."

The same page says that for trips booked on oneworld.com the ticketing airline is "the airline you are flying on the first leg of your journey". Community reports (FlyerTalk, below) say the block applies to the oneworld.com tool and that phone desks and travel agents can ticket an itinerary whose first flight is QR, either on another carrier's stock or on QR stock.

How the tool treats it, under the project's evidence standard:

| Item | Value |
|---|---|
| Severity | WARNING, never VIOLATION. A ticket starting on QR is legal under Rule 3015. |
| `rule_reference` | `Practice: oneworld.com Round the World FAQ` |
| What fires it | The first flown segment is marketed or operated by QR. |
| Advice in the message | Book by phone with a oneworld airline's RTW desk or through a travel agent, or start on another carrier. |

## Evidence

### What the 2026 filing says (authority)

| Paragraph | Text | Bearing on QR first |
|---|---|---|
| Rule 3015 0 | "First / Business / Economy RTW / Open Jaw travel via AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/NU/QF/QR/RJ/UL/WY operated services worldwide." | QR is an eligible operating carrier. |
| Rule 3015 9 | "Unlimited online/interline transfers permitted between AA/…/QR/…" | No position restriction. |
| Rule 3015 15 | "Tickets must be issued on the stock of AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/QF/QR/RJ/UL/WY." | QR stock (157) is permitted. The only stock exception is that IB/WY stock cannot be used when a JQ-operated QF flight is on the ticket. |

Nothing in the filing ties the first flight, or the ticketing carrier, to any particular airline.

### First-party practice source (justifies the WARNING)

| Source | Exact text | Checked |
|---|---|---|
| [oneworld.com Round The World](https://www.oneworld.com/round-the-world), FAQ "Where Can I Fly With Round The World?" | "Currently, it is not possible to begin your itinerary through Doha Hamad International Airport (DOH) through oneworld member Qatar Airways." | Fetched 13 Dec 2026, text matched |
| Same page, FAQ on changes | "If you booked your Round The World trip through oneworld.com, contact the ticketing airline (the airline you are flying on the first leg of your journey)" | Fetched 13 Dec 2026, text matched |

The FAQ sits on the page that sells oneworld Explorer through oneworld.com ("Book both oneworld Explorer and Global Explorer on oneworld.com" follows it directly). Read together, the two statements say that oneworld.com makes the first-leg airline the ticketing airline and will not sell a trip that starts on QR through Doha.

### Community sources (practice detail, not authority)

| Report | Source |
|---|---|
| The User Guide lists "The first carrier cannot be Qatar Airways" under "Use the online booking tool", not under the fare rules or the phone/agent sections. | [FlyerTalk oneworld Explorer User Guide](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html), page 46 |
| "The tool doesn't allow QR as your first carrier … You have to book via AA (or another OW airline), or a travel agent to have OSL-DOH as your first segment." | Same thread, later pages |
| Travel agents can plate on QR stock when QR is the first carrier (mostly ex-CAI tickets); QR itself reportedly won't do it by phone. | Same thread |
| A July 2016 post said the tool briefly allowed QR first, then the block returned. | [FlyerTalk FAQ thread, page 101](https://www.flyertalk.com/forum/oneworld/338667-oneworld-explorer-ticket-faqs-101.html) |
| AA RTW desk reported booking itineraries whose first flight was QR (e.g. OSL-DOH). | [TripAdvisor RTW planning thread](https://www.tripadvisor.com/ShowTopic-g1-i10702-k14614667-o20-RTW_planning_advice_please-Air_Travel.html) |

### Sources that could not be re-checked

- The Qatar Airways trade portal FAQ (`qatarairways.com/tradeportal/en-gb/faq/oneworld-explorer-faq.html`) was earlier quoted as "Cannot begin itinerary through DOH through oneworld member Qatar Airways". On 13 Dec 2026 it returned HTTP 403, so that quote is not used as evidence. The oneworld.com sentence above carries the same content and was verified.
- The older Qantas clue cards (May 2022, April 2025, July 2025) and the 2023 oneworld PDF also listed QR as permitted stock. They are superseded by the 27 FEB 2026 filing, which says the same thing for QR.

## Terms

| Term | Meaning |
|---|---|
| First carrier | The airline on the first flown segment. |
| Validating / plating / ticketing carrier | The airline whose ticket stock issues the ticket (QR = 157, AA = 001). In e-ticketing these are the same thing. Rule 3015 15 lists which stocks are allowed. |

On oneworld.com the first carrier and the ticketing carrier are the same by design (per the FAQ above). By phone or through an agent they can differ, because the agent chooses the validating carrier in the GDS (for example the Amadeus `FV` element). That is why the limit applies to the website and not to the fare.

The default validating-carrier logic in GDSs (IATA Resolution 852, described in [Travelport's plating-carrier help](https://support.travelport.com/webhelp/FaresAndPricing/Content/Plating%20Carrier%20Logic.htm)) is general industry practice, not part of Rule 3015.

## History (practice only)

| Date | Event | Source |
|---|---|---|
| Oct 2013 | QR joins oneworld. | [Wikipedia: Qatar Airways](https://en.wikipedia.org/wiki/Qatar_Airways) |
| ~2014 | QR added to oneworld Explorer; the online-tool block is reported soon after. | [oneworld news](https://www.oneworld.com/news/qatar-airways-and-srilankan-link-up-to-global-explorer) |
| Jul 2016 | Tool briefly reported to allow QR first. | FlyerTalk FAQ thread, page 101 |
| 2025 | Block still reported on FlyerTalk. | FlyerTalk User Guide |
| 27 FEB 2026 | Current Rule 3015 filing: QR eligible and permitted stock; no first-carrier provision. | `docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf` |
| 13 Dec 2026 | oneworld.com FAQ still says a trip cannot begin through DOH on QR. | oneworld.com Round The World page |

## Codebase status and follow-ups

- `rtw/rules/carriers.py` `QRNotFirstRule` (`qr_not_first`) is a WARNING with `rule_reference` `Practice: oneworld.com Round the World FAQ`. The legacy reference to a numbered section of our old summary was wrong and has gone; Rule 3015 19 in the 2026 filing is Children Discounts.
- Any doc that says QR "cannot" be first, or calls QR an affiliate for ticketing purposes, should say instead: oneworld.com will not sell a trip that starts on QR; by phone or through an agent it is fine; QR is a full Rule 3015 carrier and permitted ticket stock (Rule 3015 15).

## Open questions

1. The FAQ sentence says "begin your itinerary through Doha … through Qatar Airways". The tool reads that as "first flown segment marketed or operated by QR". A trip that starts in Doha on a non-QR flight (for example RJ DOH-AMM) is not flagged, because the sentence ties the block to QR.
2. Whether the website block has ever been lifted for good can only be settled by a live test on oneworld.com.
