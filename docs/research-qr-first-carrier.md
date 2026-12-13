---
spec: qr-first-carrier-restriction
phase: research
created: 2026-02-16
---

# Research: QR First Carrier Restriction on oneworld Explorer

## Executive Summary

The "QR cannot be first carrier" restriction is **NOT in the IATA Rule 3015 fare rule text**. It is a **system/ticketing constraint** of the oneworld online booking tool (xONEx), which defaults the validating carrier to the airline operating the first segment. QR appears to have opted out of serving as the default validating/ticketing carrier through this tool. The restriction is fully bypassable by booking through the AA RTW desk, a travel agent, or any GDS channel where another carrier is selected as validating carrier. QR ticket stock IS explicitly permitted in Rule 3015's sales restrictions section.

## Question 1: Is This an Actual IATA Fare Rule?

**Finding: NO. This is a system/tool restriction, not a Rule 3015 fare rule.**

| Evidence | Source |
|----------|--------|
| Rule 3015 sales restrictions list QR as permitted ticket stock: "Tickets must be issued on the stock of AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/QF/**QR**/RJ/UL" | [oneworld Rule 3015 PDF](https://www.oneworld.com/images/faqs/oneworldFAQPDF.pdf), [Qantas April 2025 clue card](https://www.qantas.com/content/dam/qac/products-and-network/oneworld-explorer-16Apr2025.pdf) |
| The restriction appears only in the FlyerTalk User Guide under "Ticket Purchase > Use the online booking tool" section, not under fare rule text | [FlyerTalk oneworld Explorer User Guide](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html) |
| FlyerTalk User Guide page 46 states the restriction as: "The first carrier cannot be Qatar Airways" in the context of the online tool | [FlyerTalk UG page 46](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide-46.html) |
| A July 2016 FlyerTalk post noted "the tool now allows pricing of itineraries where QR is the first carrier" suggesting the restriction was temporarily lifted, then re-imposed | [FlyerTalk FAQ page 101](https://www.flyertalk.com/forum/oneworld/338667-oneworld-explorer-ticket-faqs-101.html) |
| QR's own trade portal lists them as a full participant in oneworld fare products with no first-carrier restriction mentioned | [QR Trade Portal](https://www.qatarairways.com/tradeportal/en/Oneworldfareproducts.html) |

**I could NOT find any version of Rule 3015 (official oneworld PDF, Qantas clue cards, or ATPCO filings) that contains language prohibiting QR from being the first carrier.** The PDFs list QR as eligible ticket stock alongside all other oneworld carriers.

## Question 2: What Exactly Does the Restriction Say?

The restriction exists at **two distinct levels**, often conflated:

### Level 1: Online Booking Tool (xONEx)
- The oneworld online booking tool at oneworld.com determines the validating/ticketing carrier from the first segment's operating carrier
- QR has opted out of being the auto-selected validating carrier through this tool
- When you try to build an itinerary starting with a QR segment in the tool, it returns an error
- This is a **QR business decision** about their participation in the online tool, not a fare construction rule

### Level 2: QR as Validating Carrier (GDS)
- QR CAN be the validating carrier in GDS (Amadeus, Sabre) for oneworld Explorer fares
- QR ticket stock (157) is explicitly listed in Rule 3015's sales restrictions as permitted
- The issue is that QR's Amadeus-based system reportedly has "less robust" RTW pricing capabilities compared to AA's Sabre implementation
- A Sabre travel agent can plate the ticket on QR stock, particularly when QR has the first inter-TC segment

### What the Restriction is NOT
- It is NOT "QR segments cannot appear first in the itinerary"
- It is NOT "QR cannot issue oneworld Explorer tickets at all"
- It is NOT a prohibition against flying QR on the first segment

## Question 3: Can the AA RTW Desk Work Around It?

**Finding: YES. This is the standard documented workaround.**

| Data Point | Source |
|------------|--------|
| "If another airline issues the ticket, having a Qatar flight as the first segment is entirely possible. Using the AA RTW desk for the ticket's issuance is an easy workaround." | [FlyerTalk User Guide](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html) |
| Users report the AA RTW desk (1-800-247-3247) successfully booking itineraries with QR as the first flown segment (e.g., OSL-DOH on QR) | [TripAdvisor RTW planning thread](https://www.tripadvisor.com/ShowTopic-g1-i10702-k14614667-o20-RTW_planning_advice_please-Air_Travel.html) |
| "The first carrier cannot be Qatar Airways" appears ONLY in the online tool section, not in the phone booking or travel agent sections | [FlyerTalk UG page 46](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide-46.html) |
| FlyerTalk page 74 discussion suggests this stems from "reservation system constraints" not explicit policy | [FlyerTalk Booking Experiences page 74](https://www.flyertalk.com/forum/oneworld/1776577-oneworld-booking-pricing-experiences-74.html) |

**How the workaround works**: When booking by phone or through a travel agent, you can manually select the validating carrier (e.g., AA) regardless of which airline operates the first segment. The GDS `FV` element overrides the automatic validating carrier logic. AA plates the ticket on 001 stock, QR operates the first segment, everyone is happy.

## Question 4: First Carrier vs Plating Carrier vs Validating Carrier

| Term | Definition | GDS Implementation |
|------|-----------|-------------------|
| **First carrier** | Airline operating the first flown segment | Determined by itinerary |
| **Validating carrier** | Airline responsible for the fare, taxes, refunds. Determined per IATA Resolution 852 | `FV` element in PNR (Amadeus); system-determined or agent-overridden |
| **Plating carrier** | Airline whose ticket stock is used (3-digit numeric code on ticket). In modern e-ticketing, **plating carrier = validating carrier** | Same as validating carrier in GDS |
| **Ticketing carrier** | Colloquial term, same as validating/plating carrier | Same as above |

### IATA Resolution 852 Default Logic (from Travelport docs):
1. For journeys within a single IATA sub-area: carrier on the first international sector
2. For journeys crossing TC areas: carrier on the segment crossing TC areas
3. For transatlantic routes: carrier supplying the transatlantic segment
4. If selected carrier fails e-ticket checks, fallback to next eligible carrier

### Which Does the QR Restriction Apply To?
The restriction applies to QR as **validating/plating carrier as auto-determined by the online booking tool**. Since the tool uses "first segment = validating carrier" logic, and QR has opted out of being auto-selected, the tool refuses to proceed.

**Key insight**: In the online tool, first carrier = validating carrier (by tool design). In GDS/phone booking, these can be different. The restriction is about QR as validating carrier in the tool, not about QR operating the first flight.

Source: [Travelport Plating Carrier Logic](https://support.travelport.com/webhelp/FaresAndPricing/Content/Plating%20Carrier%20Logic.htm)

## Question 5: Has This Rule Changed Over Time?

| Date | Event | Source |
|------|-------|--------|
| Oct 2013 | QR joins oneworld. Initially NOT in oneworld Explorer | [Wikipedia - Qatar Airways](https://en.wikipedia.org/wiki/Qatar_Airways) |
| ~2014 | QR added to oneworld Explorer fare. First carrier restriction appears in online tool | [oneworld news](https://www.oneworld.com/news/qatar-airways-and-srilankan-link-up-to-global-explorer) |
| Jul 2016 | FlyerTalk user reports: "the tool now allows pricing of itineraries where QR is the first carrier" | [FlyerTalk FAQ page 101](https://www.flyertalk.com/forum/oneworld/338667-oneworld-explorer-ticket-faqs-101.html) |
| 2017-2022 | QR threatens to leave oneworld multiple times over disputes with Qantas. Almost succeeded in "kicking Qantas out" in 2022 | [Wikipedia - Oneworld](https://en.wikipedia.org/wiki/Oneworld) |
| 2023 | QR celebrates 10 years in oneworld. Tensions subside | [QR 10 year announcement](https://www.qatarairways.com/press-releases/en-WW/231567-qatar-airways-announces-its-10-year-anniversary-of-joining-oneworld/) |
| 2025 | Restriction still present in online tool. QR remains listed as permitted ticket stock in Rule 3015 | [FlyerTalk UG](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html) |

**QR never actually left oneworld.** Despite threats, they maintained continuous membership since 2013. The restriction fluctuated (briefly lifted ~2016, re-imposed) and appears to be a QR operational/commercial decision about their participation in the online tool.

## Question 6: What Do Official Sources Say?

| Source | What It Says About QR | QR Restriction? |
|--------|----------------------|-----------------|
| [oneworld Rule 3015 PDF](https://www.oneworld.com/images/faqs/oneworldFAQPDF.pdf) | QR listed in eligible carriers and permitted ticket stock | **No restriction found** |
| [Qantas clue card (May 2022)](https://www.qantas.com/content/dam/qac/oneworld-clue-cards/oneworld-explorer-26May22.pdf) | QR listed in carrier and stock lists | **No restriction found** |
| [Qantas clue card (April 2025)](https://www.qantas.com/content/dam/qac/products-and-network/oneworld-explorer-16Apr2025.pdf) | "Tickets must be issued on the stock of AA/AS/AT/AY/BA/CX/FJ/IB/JL/MH/QF/**QR**/RJ/UL" | **No restriction found** |
| [QR Trade Portal](https://www.qatarairways.com/tradeportal/en/Oneworldfareproducts.html) | QR participates in oneworld fare products | **No restriction mentioned** |
| [QR Trade Portal FAQ](https://www.qatarairways.com/tradeportal/en-gb/faq/oneworld-explorer-faq.html) | "Cannot begin itinerary through DOH through oneworld member Qatar Airways" | **Restriction mentioned but scoped to online tool** |
| [FlyerTalk User Guide](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html) | "The first carrier cannot be Qatar Airways" under online tool section | **Online tool restriction only** |
| [Qantas AgencyConnect](https://www.qantas.com/agencyconnect/au/en/policy-and-guidelines/clue-cards-and-quick-reference-guides/oneworld-and-global-fare-products.html) | Standard oneworld Explorer clue cards, QR in carrier list | **No restriction found** |
| BA.com trade documents (pre-2013, via Yumpu) | QR not listed at all (pre-dates QR joining oneworld) | N/A |

## Codebase Analysis

### Current Implementation

The validator currently treats this as `Severity.WARNING` with `passed=False`:

```python
# rtw/rules/carriers.py lines 23-66
class QRNotFirstRule:
    rule_id = "qr_not_first"
    rule_name = "QR Not First Carrier"
    rule_reference = "Rule 3015 SS19"  # <-- INCORRECT reference
    severity = Severity.WARNING
    message = "Qatar Airways (QR) is the first carrier. "
              "The online booking tool cannot issue tickets starting with QR; "
              "book via AA RTW desk (+1 800 843 3000) or a travel agent."
```

**Issues with current implementation**:
1. `rule_reference = "Rule 3015 SS19"` is misleading -- this restriction is NOT in Rule 3015 text
2. `passed=False` with `Severity.WARNING` is appropriate (not a VIOLATION)
3. The message text is good -- it correctly identifies the online tool limitation and suggests the workaround
4. The `01-fare-rules.md` file incorrectly states "QR CANNOT be the first flight" as if it were a hard fare rule

### Test Coverage
- `tests/test_rules/test_carriers.py::TestQRNotFirst` - 2 tests (pass/fail)
- `tests/test_integration.py::test_qr_first_warns` - checks WARNING severity
- `tests/fixtures/invalid_qr_first.yaml` - fixture with comment "violates qr_not_first rule"

### Related Files Referencing This Rule
- `01-fare-rules.md` (SS19, gotcha table) -- should clarify this is a tool restriction, not a fare rule
- `12-rtw-optimization-guide.md` -- correctly describes it as a booking constraint with workaround
- `rtw/data/carriers.yaml` (QR notes) -- says "Cannot be first carrier"
- `docs/ARCHITECTURE.md` -- lists rule as "inferred"
- `tests/fixtures/doh_implicit_asia.yaml`, `tests/fixtures/jq_codeshare_au.yaml` -- notes mention avoiding QR-first

## Feasibility Assessment

| Aspect | Assessment | Notes |
|--------|------------|-------|
| Technical Viability | High | Current implementation is largely correct; needs refinement |
| Effort Estimate | S | Minor changes to rule_reference, docs clarification |
| Risk Level | Low | No fare rule violation risk; tool limitation only |

## Recommendations for Validator

### 1. Keep as WARNING, not VIOLATION (CONFIRMED CORRECT)
The current `Severity.WARNING` with `passed=False` is the right approach. This is not a fare rule violation -- it's a booking tool limitation that can be worked around.

### 2. Fix the rule_reference
Change from `"Rule 3015 SS19"` to something like `"oneworld booking tool restriction"` or `"Tool limitation (not in Rule 3015)"`. The current reference falsely implies this is in the IATA fare rule text.

### 3. Update 01-fare-rules.md to Clarify
Section 19 currently says "QR CANNOT be the first flight" as if it were a hard fare rule. This should be clarified as a booking tool limitation, not a Rule 3015 provision. Add a note that QR IS listed as permitted ticket stock in Rule 3015's sales restrictions.

### 4. Consider Adding INFO Severity Option
For users who plan to book via AA desk or travel agent, this "warning" is not actionable -- they already know they're not using the online tool. Consider:
- `Severity.WARNING` when `plating_carrier` is not set or is "QR"
- `Severity.INFO` when `plating_carrier` is set to a non-QR carrier (indicating they plan to use a different validating carrier)

### 5. Update carriers.yaml Note
Change `"Cannot be first carrier"` to `"Cannot be first carrier in online booking tool (bypassed via AA desk/travel agent)"`

## Open Questions

1. **Has the tool restriction been permanently lifted since 2016?** One FlyerTalk post from Jul 2016 says "the tool now allows pricing of itineraries where QR is the first carrier" but current QR trade portal FAQ still says it's not possible to begin through DOH. Need a real-time test of the online tool to confirm current state.

2. **Does QR refuse to be validating carrier entirely, or just through the online tool?** Confirmed that GDS agents CAN plate on QR stock (157), but unclear if QR actively discourages agents from selecting them as validating carrier for RTW tickets.

3. **Is there a commercial reason for QR's opt-out?** Possible reasons: YQ/YR liability, Amadeus RTW pricing limitations, or commercial disagreement with other oneworld members. No official statement found.

## Quality Commands

| Type | Command | Source |
|------|---------|--------|
| Lint | `ruff check rtw/ tests/` | CLAUDE.md |
| Test (all) | `uv run pytest` | CLAUDE.md |
| Test (one file) | `uv run pytest tests/test_rules/test_carriers.py -x` | CLAUDE.md |
| Test (skip slow) | `uv run pytest -m "not slow" -x` | CLAUDE.md |
| Build | N/A (Python package, no build step) | N/A |
| TypeCheck | Not found | N/A |

**Local CI**: `ruff check rtw/ tests/ && uv run pytest -m "not slow" -x`

## Related Specs

| Spec | Relevance | mayNeedUpdate |
|------|-----------|---------------|
| 001-rtw-optimizer | Medium - QR rule is part of the validation rules engine | false |
| 002-dclass-verify | Low - D-class verification unrelated to first carrier | false |
| 003-nonstop-preverify | Low - Nonstop pre-verification unrelated | false |
| 004-route-builder | Low - Route builder may surface this warning | false |

## Sources

### Official Documentation
- [oneworld Rule 3015 PDF](https://www.oneworld.com/images/faqs/oneworldFAQPDF.pdf)
- [Qantas clue card May 2022](https://www.qantas.com/content/dam/qac/oneworld-clue-cards/oneworld-explorer-26May22.pdf)
- [Qantas clue card April 2025](https://www.qantas.com/content/dam/qac/products-and-network/oneworld-explorer-16Apr2025.pdf)
- [Qantas clue card July 2025](https://assets.ctfassets.net/m9ph4qvas97u/1rTpCPyLieyaYDcRZvIjb1/8a5cde94bd7e09c559463fce53493bed/oneworld_Explorer_18July2025.pdf)
- [QR Trade Portal](https://www.qatarairways.com/tradeportal/en/Oneworldfareproducts.html)
- [QR Trade Portal FAQ](https://www.qatarairways.com/tradeportal/en-gb/faq/oneworld-explorer-faq.html)
- [Qantas AgencyConnect oneworld](https://www.qantas.com/agencyconnect/us/en/policy-and-guidelines/fares-and-ticketing/oneworld-alliance.html)

### Community Sources
- [FlyerTalk oneworld Explorer User Guide](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html) (pages 38, 46, 51)
- [FlyerTalk oneworld Explorer FAQ](https://www.flyertalk.com/forum/oneworld/338667-oneworld-explorer-ticket-faqs.html) (pages 8, 61, 95, 101)
- [FlyerTalk Booking Experiences](https://www.flyertalk.com/forum/oneworld/1776577-oneworld-booking-pricing-experiences-67.html) (pages 67, 69, 74)
- [Australian Frequent Flyer RTW Guide](https://www.australianfrequentflyer.com.au/oneworld-explorer-rtw-guide/)

### GDS/Technical Sources
- [Travelport Plating Carrier Logic](https://support.travelport.com/webhelp/FaresAndPricing/Content/Plating%20Carrier%20Logic.htm)
- [Amadeus Validating Carrier Guide](https://servicehub.amadeus.com/c/portal/view-solution/3799061/en_US/guide-validating-carrier-overview)

### Historical Sources
- [Wikipedia - Qatar Airways](https://en.wikipedia.org/wiki/Qatar_Airways)
- [Wikipedia - Oneworld](https://en.wikipedia.org/wiki/Oneworld)
- [QR 10 Year Anniversary](https://www.qatarairways.com/press-releases/en-WW/231567-qatar-airways-announces-its-10-year-anniversary-of-joining-oneworld/)

### Internal Codebase
- `rtw/rules/carriers.py` (QRNotFirstRule, lines 23-66)
- `01-fare-rules.md` (SS19, gotcha table)
- `rtw/data/carriers.yaml` (QR entry)
- `tests/test_rules/test_carriers.py` (TestQRNotFirst)
- `tests/fixtures/invalid_qr_first.yaml`
- `tests/test_integration.py` (line 754, test_qr_first_warns)
