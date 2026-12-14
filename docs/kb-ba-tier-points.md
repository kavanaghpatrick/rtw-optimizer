# BA Tier Points on a oneworld Explorer RTW Ticket

How British Airways Club tier points (New Tier Points, NTP) are earned on a oneworld Explorer round-the-world ticket: which carriers earn by spend and which by distance, the per-class rates the `ntp` and `codeshare` commands use (`rtw/data/ntp_rates.yaml`), bonus tier points, and how the RTW fare is shared out across segments.

**Research date**: February 2026 (bonus figures updated for 1 April 2026)
**System effective**: 1 April 2025 onwards

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Tier Thresholds](#2-tier-thresholds)
3. [How Tier Points Are Earned: Two Systems](#3-how-tier-points-are-earned-two-systems)
4. [Bonus Tier Points (Permanent from Nov 2025)](#4-bonus-tier-points-permanent-from-nov-2025)
5. [Airline-by-Airline Earning Rates](#5-airline-by-airline-earning-rates)
6. [RTW Ticket-Specific Rules](#6-rtw-ticket-specific-rules)
7. [Optimization Strategies](#7-optimization-strategies)
8. [Planning Tools](#8-planning-tools)
9. [Sources](#9-sources)

---

## 1. System Overview

On 1 April 2025, British Airways replaced the old distance-based tier point system with a **revenue-based** system called "New Tier Points" (NTP). The key change:

- **BA, AA, IB marketed flights**: Earn **1 NTP per GBP 1 of eligible spend** (fare + carrier-imposed surcharges YQ/YR). Government taxes, airport charges excluded.
- **All other oneworld partner airlines**: Earn NTPs as a **percentage of great-circle distance flown**, varying by airline, booking class, and cabin.
- **Currency conversion**: Non-GBP fares are converted using the IATA 5-day exchange rate on the day of purchase.

The **marketing carrier** (the airline whose flight number appears on your ticket) determines which earning method applies, NOT the operating carrier.

---

## 2. Tier Thresholds

| Tier | NTP Required | Alternative Path |
|------|-------------|-----------------|
| **Blue** | 0 (free) | -- |
| **Bronze** | 3,500 | OR 25 BA-marketed flight segments |
| **Silver** (oneworld Sapphire) | 7,500 | OR 50 BA-marketed flight segments |
| **Gold** (oneworld Emerald) | 20,000 | -- |
| **Gold Guest List (GGL)** | 65,000 (initial; at least 52,000 from BA/BA Holidays) | 40,000 to retain (at least 32,000 from BA/BA Holidays) |
| **Lifetime Gold** | 550,000 cumulative | -- |
| **Lifetime GGL** | 1,500,000 cumulative | -- |

**Collection year**: 1 April to 31 March (annual reset).

**Segment-based path**: Bronze via 25 BA-marketed segments, Silver via 50 BA-marketed segments. Only BA flight numbers count (not QR, CX, FJ, RJ etc.).

---

## 3. How Tier Points Are Earned: Two Systems

### System A: Revenue-Based (BA, AA, IB marketed flights)

**Applies to**: British Airways (BA), American Airlines (AA), Iberia (IB/I2) marketed flights.

**Rate**: 1 NTP per GBP 1 of eligible spend.

**Eligible spend includes**:
- Base fare
- Carrier-Imposed Charges (YQ and YR surcharges)
- Cabin upgrades (online or at airport, BA-marketed only)
- Pre-paid seat selection (BA/IB marketed and operated only)
- Extra baggage pre-purchased (BA/IB marketed and operated only)

**Eligible spend excludes**:
- Government taxes and airport fees
- Non-airline charges

**Booking class is irrelevant** for these three airlines -- it is purely the GBP amount that matters. A cheap J fare earns fewer NTPs than an expensive D fare on the same route.

### System B: Distance-Based (All other partner airlines)

**Applies to**: QR, CX, FJ, RJ, AY, JL, QF, AS, MH, AT, UL, WY and all other oneworld/partner airlines NOT BA/AA/IB.

**Formula**: NTP = (great-circle distance in miles) x (percentage for booking class)

**No minimum NTP per segment** -- the calculation is purely mathematical. A short segment in a low booking class can earn very few NTPs (e.g., a 200-mile economy lowest flight at 2% = 4 NTPs).

**No status tier bonus**: Bronze/Silver/Gold members do NOT receive any extra NTPs on partner airline flights. The percentage is flat regardless of your tier.

---

## 4. Bonus Tier Points (Permanent from Nov 2025)

From **25 November 2025**, BA permanently awards bonus NTPs per flight segment based on cabin class. These are **automatic** with no registration required. From **1 April 2026** BA tiers the bonus by fare type. The figures below are the lowest (non-flex) tier from 1 April 2026, as in `rtw/data/ntp_rates.yaml` (`ba_bonus`), which the tool uses; flexible fare types earn more, and a further change is announced for 1 April 2027.

| Cabin | Bonus NTP per segment |
|-------|--------------------|
| Euro Traveller (short-haul economy) | 75 |
| Club Europe (short-haul business) | 175 |
| World Traveller (long-haul economy) | 150 |
| World Traveller Plus (premium economy) | 275 |
| Club World (long-haul business) | 500 (400 before 1 Apr 2026) |
| First | 650 (550 before 1 Apr 2026) |

**Short-haul or long-haul**: BA's offer terms count a flight as short-haul up to 2,000 miles when BA operates it, or up to 3,000 miles when a partner operates it, plus a short list of named routes (`ba_bonus_haul` in `rtw/data/ntp_rates.yaml`). Everything else is long-haul.

### CRITICAL: Bonus NTP Eligibility

These bonus NTPs apply ONLY to flights with a **BA flight number** (BA-marketed). The qualifying conditions:

- Flight must be booked under a **BA code** (BA flight number in itinerary)
- Can be **operated by** BA or any partner airline (e.g., BA codeshare on QR metal)
- **Excludes**: Economy Basic fares, Reward Flights, Avios upgrades, promotional upgrades on partner-operated flights

**For a oneworld RTW ticket**: Only segments where the marketing carrier is BA (i.e., the segment has a BA flight number) qualify for these bonuses. On a typical RTW, that means the BA-operated segments, unless BA codeshares exist on partner-operated flights.

The bonus is based on the cabin you **paid for and fly in** -- complimentary operational upgrades do not change the bonus tier.

---

## 5. Airline-by-Airline Earning Rates

### 5.1 British Airways (BA) -- Revenue-Based

**Rate**: 1 NTP per GBP 1 eligible spend + bonus NTP per segment.

BA does not use booking class percentages. The NTP earned depends entirely on ticket price (fare + YQ/YR).

**Example**: LHR-JFK return in Club World (average fare ~GBP 2,480 eligible spend):
- Base: 2,480 NTP
- Bonus: 2 x 500 = 1,000 NTP
- **Total: 3,480 NTP**

On an RTW ticket, each BA segment earns on the share of the fare allocated to it (see 6.1), plus the bonus.

### 5.2 Qatar Airways (QR) -- Distance-Based

| Fare Category | Booking Classes | % of Miles |
|--------------|----------------|-----------|
| Economy Lowest | T, O, W, G | 4% |
| Economy Low | K, M, L, V, S, N, Q | 7% |
| Economy Flexible | Y, B, H | 15% |
| Business Lowest | P | 25% |
| Business Low | R, I | 25% |
| **Business Flexible** | **J, C, D** | **50%** |
| First Low | A | 40% |
| First Flexible | F | 60% |

**Example**: DOH-NRT is about 5,160 miles. In D class (Business Flexible) it earns about **2,580 NTP**.

QR is one of the **most generous** partner airlines for NTP earning, tied with Finnair and JAL at the top tier.

### 5.3 Cathay Pacific (CX) -- Distance-Based

| Fare Category | Booking Classes | % of Miles |
|--------------|----------------|-----------|
| Economy Lowest | K, L, M, N, Q, S, V | 2% |
| Economy Flexible | Y, B, H | 7.5% |
| Premium Economy Low | R, E | 6% |
| Premium Economy Flexible | W | 12.5% |
| **Business Low** | **I, P** | **12.5%** |
| **Business Flexible** | **J, C, D** | **25%** |
| First Low | A | 20% |
| First Flexible | F | 30% |

CX earns **half QR's rate** in every equivalent class, so a CX flight earns half as much as the same distance on QR, JL or AY.

**IMPORTANT**: Cathay's Business Low (I, P) at 12.5% is notably poor. Only Business Flexible (J, C, D) at 25% provides meaningful NTP earning.

### 5.4 American Airlines (AA) -- Revenue-Based

**Rate**: Same as BA -- 1 NTP per GBP 1 eligible spend.

AA is treated identically to BA for NTP purposes: it is the total eligible spend (fare + YQ/YR in GBP) that matters, NOT the booking class.

On an RTW ticket, AA segments earn on the share of the fare allocated to them (see 6.1). Short segments usually get a small share, so they earn little.

**Note**: For AA the booking class does not change earning -- only the fare amount matters. On a oneworld Explorer business ticket, AA segments book in D like every other carrier; H is only AA's fallback when D and L are both unavailable (Rule 3015 5(b)).

### 5.5 Fiji Airways (FJ) -- Distance-Based

**International flights:**

| Fare Category | Booking Classes | % of Miles |
|--------------|----------------|-----------|
| Economy Lowest | G, N, T, V | 2% |
| Economy Low | K, L, M, S, O, Q, W | 3.5% |
| Economy Flexible | Y, B, H | 7.5% |
| **Business Low** | **I, Z** | **12.5%** |
| **Business Flexible** | **J, C, D** | **25%** |

**Domestic flights (Fiji internal):**

| Fare Category | Booking Classes | % of Miles |
|--------------|----------------|-----------|
| Economy Lowest | H, L, Q, Y | 2% |

**Example FJ segments**:

| Segment | Distance (mi) | Class D (25%) | Class I/Z (12.5%) |
|---------|--------------|---------------|-------------------|
| HKG-NAN | ~5,110 | ~1,277 NTP | ~638 NTP |
| NAN-LAX | ~5,525 | **~1,381 NTP** | ~691 NTP |
| NAN-HNL | ~3,173 | ~793 NTP | ~397 NTP |

**CRITICAL NOTE**: The RTW oneworld Explorer ticket books FJ business in **D class** (Rule 3015 5(b)), which falls under Business Flexible (25%) -- NOT Business Low (12.5%). This is extremely important for NTP optimization.

FJ has **no First Class** tier, so the maximum is Business Flexible at 25%.

### 5.6 Royal Jordanian (RJ) -- Distance-Based

| Fare Category | Booking Classes | % of Miles |
|--------------|----------------|-----------|
| Economy Lowest | H, K, L, M, N, O, Q, V, W, S | 2% |
| Economy Flexible | Y, B | 7.5% |
| **Business Low** | **I, Z** | **12.5%** |
| **Business Flexible** | **J, C, D** | **25%** |

Short segments earn little whatever the rate: CAI-AMM is about 294 miles, so it earns about **74 NTP** in D class.

### 5.7 Iberia (IB) -- Revenue-Based

**Rate**: Same as BA/AA -- 1 NTP per GBP 1 eligible spend.

**Included**: Iberia (IB), Iberia Express (I2), Iberia Regional Air Nostrum.
**Excluded**: Flights operated by Level on behalf of Iberia.

On an RTW ticket, an Iberia segment earns on its share of the fare (fare + YQ/YR), like BA and AA.

### 5.8 Other Noteworthy Airlines (for reference)

**Finnair (AY) and Japan Airlines (JL)** -- Top tier, same as QR:
- Business Flexible (J, C, D): **50%** of miles
- Business Low (R, I): 25%
- Economy Flexible (Y, B, H): 15%

**Qantas (QF)** -- Same tier as CX:
- Business Flexible (J, C, D): 25%
- Business Low (I): 12.5%

**Alaska Airlines (AS)** -- Lower tier:
- Business Flexible (J, C, D): 25%
- Business Lowest (I): 12.5%

**Oman Air (WY)** -- Lowest business rate:
- All business classes (D, J, C, I, Z): **12.5%** of miles
- First (F, A): 25%

---

## 6. RTW Ticket-Specific Rules

### 6.1 How Fare Is Allocated

On a oneworld RTW ticket, the total fare is not simply divided equally among segments. BA uses **proportionate spend allocation** based on the relative value of each flight segment. For BA/AA/IB segments, the proportional fare determines the NTP earning. For other carriers, it defaults to the distance-based formula.

The allocation method is not published in detail, so revenue-based estimates for RTW segments are rough.

### 6.2 Marketing Carrier Determines Earning Method

On an RTW ticket, each segment has a marketing carrier:
- Segments with **BA, AA, or IB** flight numbers: Revenue-based (1 NTP per GBP 1)
- Segments with **any other airline** flight number (QR, CX, FJ, RJ, etc.): Distance-based (percentage of miles)

**On a typical RTW, each segment flies under its own carrier code** (QR for Qatar, CX for Cathay, FJ for Fiji, etc.), so most segments will use the distance-based system.

### 6.3 Issuing Carrier Matters

The airline that **issues** (tickets) the RTW affects how NTPs are calculated:

- **BA-issued RTW**: BA can see the fare breakdown; BA/AA/IB segments earn based on eligible spend as shown in Manage My Booking.
- **AA-issued RTW**: AA uses proportionate spend data that is communicated to BA for BA/AA/IB segments.
- **Other carrier-issued RTW** (e.g., JAL, QR): If fare data is NOT shared with BA, the system may default to distance-based calculations even for BA segments. One FlyerTalk data point showed a BA segment on a JAL-issued RTW earning NTPs based on GBP 164.67 proportional spend for MAD-LHR.

If earning on the BA/AA/IB segments matters, a BA- or AA-issued ticket gives the most transparent fare allocation.

### 6.4 Codeshare vs Own-Code Flights

On an RTW ticket, flights typically operate under their own code (not codeshares). This means:
- QR DOH-NRT: Marketed by QR -> distance-based
- BA LHR-JFK: Marketed by BA -> revenue-based
- AA MIA-JFK: Marketed by AA -> revenue-based

If a segment were booked as a BA codeshare on QR metal (e.g., BA code on a QR-operated flight), it would earn revenue-based AND qualify for bonus NTPs. Rule 3015 4(j) allows this kind of codeshare: a flight sold under one of the 16 Explorer carriers' codes and operated by another of them. In practice, desks do not always offer the codeshare version of a flight, so confirm with the ticketing agent. The `codeshare` command lists the flight numbers a leg is sold under and what each would earn (see section 8).

### 6.5 Surface Sectors

Surface sectors (non-flown connections) earn **zero NTPs**. They are not flights and have no eligible spend or distance.

### 6.6 Bonus NTP on RTW Tickets

The bonus NTP (75-650 per segment depending on cabin) applies ONLY to BA-marketed segments. On a typical RTW:
- A BA long-haul flight such as JFK-LHR earns **500 bonus NTP** in Club World, or 650 in First
- A BA short-haul flight in Club Europe earns **175 bonus NTP**
- All other carrier segments: **No bonus NTP**

### 6.7 YQ/Fuel Surcharges on RTW Tickets

YQ/YR surcharges are embedded in the RTW fare and count toward eligible spend for BA/AA/IB segments. For partner airlines using distance-based earning, YQ is irrelevant -- only miles flown and booking class matter.

DONE4 RTW tickets have surcharges baked into the fare, so you cannot separately identify the YQ component. For BA/AA/IB segments, the full proportional fare (including embedded YQ) becomes the eligible spend.

---

## 7. Optimization Strategies

### 7.1 Maximize Distance-Based Segments

For partner airlines, longer distances earn more NTPs. The most valuable segments are long flights on the 50% carriers in D class:
- QR DOH-NRT (about 5,160 mi at 50%): about 2,580 NTP
- FJ NAN-LAX (about 5,525 mi at 25%): about 1,381 NTP
- FJ HKG-NAN (about 5,110 mi at 25%): about 1,277 NTP

### 7.2 QR, JL and AY Are the Most NTP-Efficient Airlines

Qatar Airways, Japan Airlines and Finnair earn **50% of distance** in D class, against 25% for FJ, CX, QF, RJ, MH, AS, AT and UL, and 12.5% for WY. Every mile on these three carriers is worth double what it is on CX or FJ.

Where two carriers can cover the same stretch, the 50% carrier doubles the earning. For example, QR DOH-HKG (about 3,910 mi) earns about 1,955 NTP in D, while the same distance on a 25% carrier earns about 977.

### 7.3 CX Earns Poorly -- Minimize CX Mileage

CX at 25% in D class is half of QR's 50%. If tier points matter, avoid adding CX segments where a 50% carrier flies the same route.

### 7.4 Booking Class Matters Enormously for Partners

The difference between Business Low and Business Flexible is often 2x:
- FJ D class: 25% vs FJ I class: 12.5%
- QR D class: 50% vs QR I class: 25%
- CX D class: 25% vs CX I class: 12.5%

WY is the exception: every business class earns 12.5%, so D earns no more than I.

**Ensure the RTW ticket books in D class throughout**. Rule 3015 5(b) sets D for business on every carrier except Finnair domestic flights (Y) and NU international flights (E); a segment drops below D only when business is not offered or not available on that flight.

### 7.5 Partner Airline Tier Groupings (NTP Generosity Ranking)

**Tier 1 (Most Generous -- 50% in D class)**:
- Qatar Airways (QR)
- Finnair (AY)
- Japan Airlines (JL)

Aer Lingus (EI) also earns 50% in D, but it is not one of the 16 carriers a oneworld Explorer fare can be used on (Rule 3015 0).

**Tier 2 (25% in D class)**:
- Fiji Airways (FJ)
- Cathay Pacific (CX)
- Royal Jordanian (RJ)
- Qantas (QF)
- Alaska Airlines (AS)
- Royal Air Maroc (AT)
- Malaysia Airlines (MH)
- SriLankan Airlines (UL)

**Tier 3 (12.5% in D class)**:
- Oman Air (WY)

**Revenue-Based (varies by fare)**:
- British Airways (BA)
- American Airlines (AA)
- Iberia (IB)

---

## 8. Planning Tools

- **`python3 -m rtw ntp FILE.yaml`** estimates the tier points for a whole itinerary with the rates above, segment by segment.
- **`python3 -m rtw codeshare ORIGIN DEST DATE`** lists every flight number selling a leg (from ExpertFlyer), shows the tier-point rate each would earn, and flags the best bookable swap. An Explorer fare may not let a coupon be moved to another flight number, so confirm with the ticketing agent.
- **xONEx NTP calculator** (https://xonex.pages.dev), built by a FlyerTalk member: works for D/AONE routes with the BA, AY and IB programmes. It uses airport coordinates, so expect +/- 20 tier points of variance from the official figure. Useful for planning, not definitive.

---

## 9. Sources

- [BA.com - Earning tier points on flights](https://www.britishairways.com/content/the-british-airways-club/about-tier-points/flights) -- Official partner airline earning tables (scraped Feb 2026)
- [BA.com - About tier points](https://www.britishairways.com/content/the-british-airways-club/about-tier-points) -- Eligible spend definition, thresholds
- [BA.com - Tiers and benefits](https://www.britishairways.com/content/the-british-airways-club/about-the-club/tiers-and-benefits) -- Tier thresholds and benefits
- [FlyerTalk - Tier points for around the world tickets](https://www.flyertalk.com/forum/british-airways-british-airways-club/2186761-tier-points-around-world-tickets.html) -- RTW ticket NTP data points
- [FlyerTalk - How to calculate BA tier points with new system if earned through Qatar](https://www.flyertalk.com/forum/british-airways-british-airways-club/2185962-how-calculate-ba-tier-points-new-system-if-earned-through-qatar.html) -- QR NTP examples
- [FlyerTalk - BAC Tier points on partner airlines](https://www.flyertalk.com/forum/british-airways-british-airways-club/2183912-bac-tier-points-partner-airlines.html) -- Partner earning discussion
- FlyerTalk codeshare/xONEx thread (#2127599) -- the xONEx NTP calculator
- [Head for Points - Which airlines earn most tier points on BA](https://www.headforpoints.com/2025/01/20/earn-tier-points-from-british-airways-airline-partners/) -- Partner ranking analysis
- [Head for Points - BA club tier point bonuses permanent](https://www.headforpoints.com/2025/11/21/british-airways-club-tier-point-bonuses/) -- Bonus NTP permanence
- [BA Media Centre - Introducing The British Airways Club](https://mediacentre.britishairways.com/news/30122024/introducing-the-british-airways-club-more-ways-to-earn-tier-points-than-ever-before)
- [BA Media Centre - Feb 2025 Update](https://mediacentre.britishairways.com/news/05022025/the-club-gets-more-rewarding-as-british-airways-improves-and-extends-its-bonus-tier-point-offer-and-gives-more-detail-on-the-many-ways-members-can-achieve-bronze-silver-and-gold-status)
- [Pointszilla - Ultimate guide to BA tier points](https://pointszilla.com/how-do-you-get-ba-tier-points)
- [AwardWallet - BA segment-based status earnings](https://awardwallet.com/news/british-airways-club/elite-status-changes-2025/)
- [LoyaltyLobby - BA revenue-based tier points](https://loyaltylobby.com/2024/12/30/british-airways-moves-to-revenue-based-tier-points-from-april-1-2025-read-it-weep/)
