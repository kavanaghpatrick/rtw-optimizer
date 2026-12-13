# Segment Dropping & Mid-Trip Changes on oneworld Explorer RTW Tickets

Knowledge base covering the rules, risks, and strategies for dropping, skipping, rebooking, and managing segments on oneworld Explorer (Rule 3015) tickets. Compiled from FlyerTalk community reports, the oneworld Explorer Rule 3015 filing dated 27 FEB 2026, and real-world booking experiences.

**Sources**: FlyerTalk oneworld Explorer User Guide (#2008084, 60+ pages), origin/return thread (#1417740), checked luggage thread (#2146157), cancellation/refund thread (#2183904), downgrade/re-upgrade thread (#2170176), skip-segments thread (TravelBuzz #1594089), Rule 3015 (27 FEB 2026 filing, `docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf`), AA RTW desk data points.

**Rule status**: Re-checked against the 27 FEB 2026 filing on 2026-12-13. Fare-rule statements cite its paragraph ids ("Rule 3015 16(a) item 2c" = paragraph 16(a), "2. After departure", item "c"). Most of this page is **Practice**: coupon sequence, throwaway segments, baggage and passenger-rights rules come from carriers' conditions of carriage, IATA baggage practice and national regulations, not from Rule 3015.

---

## 1. The Coupon-Order Rule (Sequential Use Requirement)

### The Rule (Practice: carriers' conditions of carriage)

Airline tickets contain electronic "coupons" for each flight segment. Carriers' conditions of carriage require coupons to be used in sequential order. If a passenger fails to use a coupon (no-show), the airline's system automatically cancels all remaining downstream coupons.

Rule 3015 itself only prices the no-show: "No Show requires rebooking at a charge of USD 125" after departure (Rule 3015 16(a) item 2c), and a cancellation/no-show after ticketing forfeits 10% of an economy fare or 5% of a business/first fare (Rule 3015 16(b) item 1).

**This is the single most important booking practice for RTW ticket holders.**

### How It Works on RTW Tickets

| Scenario | Result |
|----------|--------|
| Miss segment 3 of 12 without calling | Segments 4-12 cancelled automatically |
| Miss segment 12 of 12 (last segment) | No downstream segments to cancel -- see section 2 |
| Call before departure to remove segment 3 | Agent can rebook/restructure; remaining segments preserved |
| Airline cancels your flight (IRROPS) | Airline must rebook you; remaining segments protected |

### The Mechanism

The cancellation is automatic in the GDS (SABRE for AA-ticketed, Amadeus for BA/QR-ticketed). When departure time passes and the passenger hasn't checked in, the reservation system flags the coupon as "no-show" and sends a cascading cancellation to all subsequent segments. This happens within minutes to hours of the scheduled departure.

### Protection: Always Call First

If you cannot make a flight:

1. **Call the AA RTW desk BEFORE the scheduled departure time** (+1-800-247-3247)
2. Request protection on the next available flight, or request the segment be removed
3. Get explicit confirmation that remaining segments are preserved
4. If removing a segment, this is a ticketed-point change ($125 per transaction, Rule 3015 16(a) items 1b, 2b) -- bundle with any other desired routing changes to pay only once

### Surface Sectors and No-Shows

Surface sectors (ground transport between cities) create a grey area. The GDS technically has a coupon for the surface sector, but since it is not a "flown" segment, no-showing should not trigger the cascade. However, this is not guaranteed across all GDS implementations. If your itinerary contains surface sectors you plan to traverse by other means, verify with the booking agent that the system will not flag a no-show.

---

## 2. Dropping the Last Segment

### The "Indigestion" Principle

This refers to the well-known FlyerTalk observation (experienced posters in thread #1417740, including Dr. HFH) that dropping the final segment of an RTW ticket is practically tolerated, though not officially sanctioned.

### The Theory (What the Rules Say)

Rule 3015 requires the ticket to be built to return to its origin (4(c)) but says nothing about an unused final coupon. The right to reprice comes from carriers' conditions of carriage, which let the airline recalculate the fare if the passenger does not use the coupons as ticketed. For an RTW ticket, this means:

- If you skip the last segment (e.g., SIN-OSL on a ticket originating in OSL), the airline could recalculate individual sector fares for every segment you did fly
- Point-to-point business class fares on long-haul routes can easily exceed the entire RTW fare
- The theoretical liability could be thousands of dollars more than the RTW fare paid

### The Practice (What Actually Happens)

**No FlyerTalk member has reported fare recalculation being enforced for skipping the final segment.** The consensus from hundreds of data points:

- Airlines do not retroactively reprice completed RTW tickets when the last segment is unused
- The unused coupon value is simply forfeited
- No ADM (Agency Debit Memo) has been reported to travel agents for passengers who skipped the final segment
- The "indigestion" comment refers to the fact that enforcing recalculation would create enormous administrative overhead for minimal revenue recovery

### Practical Considerations

| Factor | Advice |
|--------|--------|
| **Checked luggage** | If you have checked bags on the penultimate flight, they will be tagged through to the final destination. See section 3. |
| **Carry-on only** | Travel carry-on only on the penultimate segment if you plan to skip the last segment |
| **Tax refund** | You may be able to claim a refund on airport taxes for the unused segment (varies by airline and jurisdiction) |
| **Fare lock** | Practice: after the first flight Rule 3015 16(a) mentions no fare difference, and skipping the last coupon has not been reported to trigger repricing |
| **Immigration** | If you exit the airport at the penultimate destination without continuing, ensure you have the right visa/entry clearance for that country |

### When Dropping the Last Segment Makes Sense

- Your RTW origin is a cheap-fare city (e.g., OSL, CAI) but you actually live elsewhere (e.g., London)
- The last segment is a short positioning flight you no longer need
- Schedule changes have made the final segment impractical
- You want to stay longer at the penultimate destination

---

## 3. Checked Luggage Complications

### Interline Baggage on RTW Tickets

RTW tickets involve multiple carriers across a single ticket. Baggage handling follows these principles:

#### Through-Check Rules

- **Same-ticket connections (<24h)**: Bags should be checked through to the final destination of the connected itinerary
- **Stopovers (>24h)**: Bags must be collected at the stopover city -- they cannot be checked through a stopover
- **Different carriers on same ticket**: Interline baggage agreements within oneworld mean bags transfer between carriers at connections

#### Baggage Allowance Confusion

Rule 3015 0 sets the floor: "Two free pieces of 23 kilos each shall be permitted for checked bags. Additional allowances may apply. Refer to individual carrier websites." Everything below about which carrier's allowance applies is IATA/carrier practice.

| Situation | Allowance Applied |
|-----------|-------------------|
| Single carrier, single segment | That carrier's business class allowance |
| Multi-carrier connection | Most Significant Carrier (MSC) principle determines the allowance for the entire journey |
| Different carriers on different days | Each journey segment uses its own carrier's allowance |

The "Most Significant Carrier" for a connected journey is typically the carrier operating the longest international segment. On a business class RTW ticket, most oneworld carriers allow 2x32kg (or 2x23kg on AA domestic), and the fare rule guarantees at least 2x23kg (Rule 3015 0), so the practical impact is minimal.

#### When Skipping a Segment Creates Luggage Problems

**Scenario**: You plan to skip the last segment (e.g., SIN-OSL). Your bags are checked from the previous city through SIN to OSL.

**Problem**: Your bags will be loaded onto the SIN-OSL flight. When you don't board:
- Security regulations require the airline to offload your bags (ICAO requires passenger-bag matching on international flights)
- The bags will be held at SIN airport
- You must arrange to collect them from the airline's baggage office
- This can involve significant delays and bureaucracy

**Solution**: Travel carry-on only on the penultimate segment, or:
1. At check-in for the penultimate flight, request bags be checked only to the intermediate point (your actual final destination)
2. Some agents will comply; others will insist on checking to the ticketed destination
3. If bags are checked through, go to the transfer desk at the intermediate airport and request bags be pulled

#### Practical Tips for RTW Luggage Management

1. **Pack light**: Business class allowance is generous, but transferring bags across 8-16 segments creates wear and handling risk
2. **Carry essentials on-body**: Medications, electronics, documents should never be in checked luggage on a multi-segment ticket
3. **Tag with contact details**: Include your next destination and phone number on bag tags, not just your home address
4. **Photograph bags**: Before departure, photograph each bag for identification in case of mishandling
5. **Know each carrier's business class allowance**: While most allow 2x32kg, some carriers have lower limits
6. **Short connections**: Allow 2+ hours minimum for interline connections -- bag transfer between oneworld carriers can be slow at some airports

---

## 4. Rebooking Rules: What's Free, What Costs $125, What Triggers Repricing

### The Three Tiers of Changes

#### Tier 1: Changes With No Rule Fee

"Changes are permitted provided ticketed points remain the same", with no fee stated (Rule 3015 16(a) items 1a, 2a). "Local service fees may apply" (Rule 3015 16), and before departure a change to the first coupon charges any fare increase (16(a) item 1a).

| Change | Conditions |
|--------|------------|
| **Date/time changes** | Any segment, any number of times, subject to availability in the 5(b) booking code |
| **Carrier substitution (same route)** | E.g., switching SIN-HKG from CX to MH (same airports) |
| **Flight number changes** | E.g., earlier/later flight same day, same carrier, same route |

**Key insight**: Date changes carry no rule fee and are unlimited. This is the foundation of the "dummy dates" strategy -- book with placeholder dates, change to actual dates when ready.

#### Tier 2: $125 Fee Changes (Routing Changes, No Repricing After First Flight)

| Change | Fee | Notes |
|--------|-----|-------|
| **Add/remove a city** | $125 per transaction | E.g., adding a HKG stopover |
| **Reorder cities** | $125 per transaction | E.g., swapping NRT and HKG order |
| **Stopover <-> transfer conversion** | $125 per transaction | Changing >24h stay to <24h or vice versa (Practice: treated as a ticketed-point change) |
| **Drop a segment** | $125 per transaction | Removing a flight from the itinerary |
| **Add a segment** | $125 per transaction | Adding a new flight (within the 16-segment limit, Rule 3015 4(h)) |

"Changes to ticketed points are permitted at a charge of USD 125 per transaction" (Rule 3015 16(a) items 1b, 2b). Before departure, any fare increase is charged as well (item 1b).

**Critical consolidation rule**: The $125 fee is per change transaction, not per segment changed. Bundle all routing changes into a single phone call = one $125 fee. Making the same changes across two calls = two $125 fees.

**Per-person** (Practice): The fee is applied per ticket, so $125 per person. Two travelers making the same changes = $250 total.

#### Tier 3: Repricing Triggers (Fare Recalculation)

| Change | Cost |
|--------|------|
| **Adding a continent** | Ticket recalculated to the higher tier (e.g., DONE3 to DONE4) + taxes. The USD 125 rerouting fee applies only if the resulting fare is not higher (Rule 3015 16(a) item 2d). |
| **Upgrading cabin class** | New fare "without fee"; whole ticket only, not by sector (Rule 3015 16(c)). |
| **Downgrading cabin class** | Not addressed by Rule 3015. Practice: $125 fee, **no refund** of fare difference. |
| **Changing first segment before flying it** | The fare difference is charged if the fare has risen since ticketing (Rule 3015 16(a) item 1a). Reported cases of $6,000+ increases. |

### The "Fly First to Lock Fare" Strategy

This is one of the most important strategies for RTW ticket management:

**Before flying the first segment**: The fare is "live". A ticketed-point change, or any change to the first coupon, charges the difference if the published fare has risen since ticketing (Rule 3015 16(a) items 1a, 1b). Date changes to later coupons do not. If fares have increased since booking, this can cost thousands.

**After flying the first segment**: The rule mentions no fare difference (16(a) items 2a, 2b), so in practice the base fare is locked; only taxes and surcharges are recalculated. The exception is a change that adds a continent (16(a) item 2d).

| Timing | Change first segment | Change later segments |
|--------|---------------------|----------------------|
| **Before first flight** | HIGH RISK -- fare difference if the fare has risen | Routing: $125 + fare difference if risen; Dates: no rule fee |
| **After first flight** | N/A (already flown) | Routing: $125, Dates: no rule fee. Base fare locked unless a continent is added. |

**Strategy**: Fly the first segment as early as possible, even if the rest of the itinerary is not finalized. Use a short, cheap segment from your origin city as the first flight. Once flown, travel home from your last stopover must start within 12 months of that first departure (Rule 3015 7).

**Real-world report**: A FlyerTalk user changed their first segment date before flying and was hit with a $6,000+ repricing. The base fare had increased between original booking and the change date.

### Tax and Surcharge Recalculation

Even after fare lock, taxes and carrier surcharges (YQ/YR) recalculate on routing changes:

- Adding a UK departure adds APD (~GBP 244-253 for premium class)
- Switching carriers changes YQ (e.g., QF to AA saves ~$1,200 on a SYD-LAX segment)
- Removing a segment may reduce total taxes, but **tax decreases may NOT be refunded** (multiple FlyerTalk reports)

---

## 5. Re-Upgrading After Involuntary Downgrade

### When Downgrades Happen

Involuntary downgrades on RTW tickets occur when:

1. **Aircraft swap**: Airline changes from a plane with business class to one without (or with fewer J seats)
2. **Overbooking**: Business class is oversold and you are bumped to economy
3. **Equipment downgrade**: Wide-body replaced with narrow-body, fewer business seats
4. **D-class oversold**: Multiple RTW passengers on same flight exceeds D-class allocation

### Your Rights Under EU261/US DOT

These are passenger-rights laws, not Rule 3015. The fare rule itself gives no compensation for a lower-class segment: "The fare for the highest class used applies, without compensation" (Rule 3015 5(b)). Figures below are summaries, not checked against the regulations' text.

| Regulation | Applies When | Compensation |
|------------|-------------|--------------|
| **EU 261/2004** | EU departure or EU carrier arrival | Partial fare refund for a downgrade; fixed compensation (EUR 250-600) applies to denied boarding |
| **US DOT** | US departure or US carrier | Refund of the fare difference for a downgrade; 200-400% of the one-way fare is denied-boarding compensation, a separate case |
| **Montreal Convention** | International flights | Airline liable for damages from denied boarding |

### Re-Upgrading on RTW Tickets

The key question from the FlyerTalk thread: if you are involuntarily downgraded on one segment, can you get re-upgraded later?

**Options**:

1. **Same flight, later date**: Call the booking desk and request rebooking to a date where D-class is available. This is a date change (free) if the route stays the same.

2. **Different flight, same route**: If another carrier flies the route with D-class available, request a carrier change. This is free (same-route carrier substitution).

3. **Accept downgrade + compensation**: Fly in economy on that segment. The fare rule gives nothing back: "The fare for the highest class used applies, without compensation" (Rule 3015 5(b)). Any refund comes from passenger-rights law or the carrier. On an RTW ticket, the "fare difference" calculation is complex -- it is not simply the difference between J and Y one-way fares, but rather the pro-rated difference based on the RTW fare structure.

4. **Post-departure upgrade**: If D-class opens up after ticketing but before the flight, some carriers will process a free upgrade:
   - CX has reissued with "NO ADC" (no additional charge) when D became available
   - AA desk can process post-ticketing upgrades
   - QF has done it under pressure but resists initially

### Practical Approach

1. **Do not accept the downgrade at the gate without documenting it**: Get written confirmation of the involuntary nature and the downgrade details
2. **Call the AA RTW desk immediately**: Request rebooking to restore business class, either on a different date or different carrier
3. **If no D-class available on any option**: Accept the downgrade, fly in economy, and file for compensation under EU261 or DOT rules
4. **Do not attempt to "upgrade" the whole ticket**: The fare is set by the highest class travelled (Rule 3015 0), and upgrading by sector is not permitted (Rule 3015 16(c) item 4), so a higher cabin means repricing the whole ticket. The re-upgrade only applies to restoring the original booked cabin.

### Downgrading by Choice

If you voluntarily want to downgrade a specific segment (e.g., a short domestic hop where business class adds no value):

- **Only where business is not offered or available**: Rule 3015 5(b) lets you travel in a lower class, in that class's booking code, when first or business "is not offered or available", with no compensation. It does not provide for choosing economy when business is available.
- **Downgrading the entire ticket**: Not addressed by Rule 3015. Practice: $125 fee, no refund of fare difference. This is almost never worthwhile.

---

## 6. Cancellation and Refund Rules

Rule 3015 16(b) sets the penalties. "Local service fees may apply on ... refund" (Rule 3015 16).

### Before First Flight Departure

| Action | Fee | Refund |
|--------|-----|--------|
| **Full cancellation** | Forfeit 5% of the ticketed fare (business/first) or 10% (economy), Rule 3015 16(b) item 1 | Fare minus the forfeit + refundable taxes |
| **Visa or entry permit refused** | None, with official documentation attached to the refund request (Rule 3015 16(b) item 2) | Full refund |
| **Within 24 hours of booking** | Usually free if the US DOT 24-hour rule covers the purchase (a US regulation, not Rule 3015) | Full refund |
| **Partial cancellation (remove segments)** | $125 ticketed-point change (Rule 3015 16(a) item 1b), plus any fare increase | No refund for removed segments; taxes may adjust |

### After First Flight Departure

| Action | Fee | Refund |
|--------|-----|--------|
| **Cancel remaining segments** | The same 5%/10% forfeit | "the difference between the fare paid and the fare for the transportation used less the fee specified in (1) above" (Rule 3015 16(b) item 3) |
| **Refund of unused portion** | 5%/10% forfeit deducted | (fare paid) - (fare for the transportation used) - (5%/10% forfeit). In practice the used part is priced at one-way fares, so this can result in zero refund if used segments' point-to-point fares exceed the RTW fare. |

### Tax Refunds

- **Airport taxes** for unused segments are generally refundable (APD, airport charges)
- **Carrier surcharges (YQ/YR)** are NOT refundable on most airlines
- **Fuel surcharges**: Treatment varies by carrier and jurisdiction
- **Timeline**: Tax refunds can take 8-12 weeks to process

### The Refund Trap

**Warning**: If you cancel an RTW ticket after partial use, the refund is the fare paid minus "the fare for the transportation used" minus the 5%/10% forfeit (Rule 3015 16(b) item 3). In practice airlines price the segments already flown at one-way point-to-point published fares. Because business class one-way fares are extremely expensive (often $3,000-8,000+ per long-haul segment), the "used fare" can easily exceed the total RTW fare paid. In this case, the refund is zero.

**Example**: You paid $6,000 for a DONE4 ticket and flew 4 long-haul segments before cancelling. The airline calculates:
- Segment 1 (OSL-DOH): one-way J = $3,500
- Segment 2 (DOH-SIN): one-way J = $2,800
- Segment 3 (SIN-SYD): one-way J = $2,200
- Segment 4 (SYD-NRT): one-way J = $3,100
- Total "used" value: $11,600 (exceeds the $6,000 RTW fare)
- Refund: $0

This is why partial-use cancellation is almost never financially sensible on RTW tickets.

### Strategy: Keep the Ticket Active

Rather than cancelling, consider:
1. **Change remaining segments** to destinations you actually want ($125 fee)
2. **"Park" the ticket**: Rebook remaining segments to later dates, decide later (date changes carry no rule fee, Rule 3015 16(a) item 2a). Stay within the maximum stay: travel home from the last stopover must start within 12 months of the first departure (Rule 3015 7)
3. **Use remaining segments for short trips**: Even domestic flights within North America use segment value
4. **Let it expire**: If fewer than ~3 segments remain and none are useful, simply let the ticket expire. The loss is minimal compared to cancellation penalty + zero refund.

---

## 7. The "Fly First to Lock Fare" Strategy (Detailed)

### Why This Works

The oneworld Explorer fare is a published fare (Rule 3015 0: "Fares: Refer GDS"). Published fares are subject to periodic increases. Before departure, changing the first coupon or any ticketed point charges any fare increase (Rule 3015 16(a) items 1a, 1b); after departure the rule mentions no fare difference unless a continent is added (16(a) items 2a, 2b, 2d). So the fare is effectively locked once the first coupon is "lifted" (i.e., the first flight is flown).

### The Sequence

```
1. Book RTW ticket at current published fare
2. Fly first segment as soon as possible (even a short domestic hop)
3. Base fare is now locked at the rate you booked (16(a) item 2;
   adding a continent still recalculates, item 2d)
4. Make any routing changes needed ($125 per transaction, no repricing, item 2b)
5. Change dates freely (no rule fee, item 2a; local service fees may apply)
6. Start travel home from the last stopover within 12 months of the
   first departure (Rule 3015 7)
```

### Optimal First Segment

Choose a first segment that is:
- **Short and cheap**: Minimize the YQ and taxes on this throwaway segment
- **Available soon**: Fly it within days of booking to lock the fare quickly
- **On a low-YQ carrier**: AY (Finnair) is ideal (~$10 YQ). E.g., OSL-HEL on Finnair
- **Practical**: Ideally, the first segment is also useful for your actual itinerary

### Risk If You Don't Lock

Fare increases are unpredictable. FlyerTalk reports of fare increases ranging from $500 to $2,000+ between filing periods. If you book at $5,958 (DONE4 ex-OSL) and the fare increases to $6,500 before you change the first segment date, the system may reprice at $6,500.

### The "Segment 1 Date Change" Trap

**Critical warning**: Changing the DATE of the first segment before flying it charges any fare increase since ticketing (Rule 3015 16(a) item 1a), and has been reported to cost thousands. The safest approach:
- Book segment 1 with a date you can actually fly
- Fly it
- Then make all other changes

If you must change the first segment date:
- Do it as close to the original booking date as possible (before the next fare filing)
- Confirm with the agent that the base fare has not changed
- If the fare has increased, consider cancelling within 24 hours and rebooking, if the US DOT 24-hour rule covers your purchase (a US regulation; otherwise Rule 3015 16(b) item 1 forfeits 5% or 10% of the fare)

---

## 8. Practical Tips for Managing Segment Changes Mid-Trip

### Before Departure (Planning Phase)

| # | Tip | Why |
|---|-----|-----|
| 1 | **Fly first segment immediately** | Locks base fare (Rule 3015 16(a) items 1a, 1b vs 2a, 2b) |
| 2 | **Use dummy dates for uncertain segments** | Date changes carry no rule fee; flights after the first international flight may be open-dated (Rule 3015 5(a)) |
| 3 | **Bundle all routing changes into one call** | One $125 fee per transaction covers all simultaneous routing changes (16(a) items 1b, 2b) |
| 4 | **Book one segment at a time with the agent** | Practice: prevents married-segment restrictions on availability |
| 5 | **Keep 24+ hour gaps at international connections** | Practice: creates stopovers (not transits), prevents segment marriage. Stopovers are unlimited except at most 2 in the continent of origin (Rule 3015 8) |
| 6 | **Save PNR and e-ticket numbers offline** | Essential for any mid-trip phone calls to the booking desk |

### During the Trip

| # | Tip | Why |
|---|-----|-----|
| 1 | **Check itinerary on AA.com weekly** | Airlines make silent schedule changes that can cascade |
| 2 | **NEVER no-show without calling first** | Practice: all downstream segments cancelled (coupon-order rule). Rule 3015 16(a) item 2c charges USD 125 to rebook |
| 3 | **Call before departure time, not after** | Once departure passes, the no-show cascade may already be triggered |
| 4 | **Carry a printed itinerary with all PNR/ticket numbers** | Airport agents at foreign airports may need the full reference |
| 5 | **Have travel agent contact as backup** | AA RTW desk is not 24/7; a TA can cover off-hours emergencies |
| 6 | **Monitor D-class availability on upcoming segments** | If availability drops to 0, call to get protection or rebook before it's too late |
| 7 | **Verify ticket 24h after any change** | Automated ticketing systems can silently revert changes |

### Schedule Change Leverage

When an airline involuntarily changes your schedule, you gain leverage:

1. **Free routing changes** (Practice: carrier schedule-change policy, not Rule 3015): If QR changes your DOH-SIN flight time significantly, you can request a free rerouting (routing change fee waived for involuntary schedule changes)
2. **Consolidate desired changes**: Bundle changes you wanted to make anyway with the involuntary rerouting = all changes are free
3. **Document the involuntary change**: Screenshot the schedule change notification as evidence in case the agent disputes the fee waiver

### Emergency Mid-Trip Changes

If you need to make urgent changes while travelling:

| Situation | Action |
|-----------|--------|
| Missed connection (airline's fault) | Airline must rebook you; contact operating carrier at the airport |
| Missed connection (your fault) | Call AA RTW desk immediately; request protection on next flight. A no-show rebooking is USD 125 under Rule 3015 16(a) item 2c, often waived as goodwill (Practice) |
| Medical emergency | Call AA desk; request date change (no rule fee) to postpone segment; get medical documentation. Rule 3015 16 lets fees be waived for "certified death/illness of the passenger or passenger's immediate family member or accompanying passenger" |
| Want to extend a stopover | Call AA desk; change dates (no rule fee); confirm D-class on new date; stay within the 12-month maximum stay (Rule 3015 7) |
| Want to skip a segment | Call AA desk BEFORE departure; request segment removal ($125, Rule 3015 16(a) item 2b); remaining itinerary preserved |
| Airport closed / natural disaster | IRROPS protection applies; airline must rebook at no charge |

### The "Flat Tire" Rule (Practice)

There is no alliance-wide "flat tire" rule on oneworld, and Rule 3015 has none. However:

- **Single-ticket protection**: If you miss a connection because the operating carrier's inbound flight was late, the operating carrier must rebook you on the next available flight at no charge
- **Self-connecting**: If you booked a stopover (>24h) between two segments, you have no protection if you miss the second flight -- this is treated as a new journey
- **Same-day connections on the same ticket**: Protected under the contract of carriage if the connection was missed due to airline delay

---

## 9. Summary Decision Matrix

| I want to... | Can I? | Cost | Risk |
|--------------|--------|------|------|
| Skip the last segment | Yes (practically) | $0 | Theoretical repricing under conditions of carriage (never enforced per FT data) |
| Skip a middle segment | NO -- not without calling | N/A | Practice: all downstream segments cancelled; USD 125 to rebook (Rule 3015 16(a) item 2c) |
| Remove a middle segment | Yes, call before departure | $125 (16(a) items 1b, 2b) | Must restructure routing to remain Rule 3015 compliant |
| Change dates on any segment | Yes | No rule fee (16(a) items 1a, 2a) | Subject to D-class availability; first coupon before departure: fare difference if risen |
| Change carrier on same route | Yes | No rule fee | Subject to D-class availability |
| Add a new city/segment | Yes (up to 16 segments, Rule 3015 4(h)) | $125 | Taxes/surcharges recalculate |
| Add a continent | Yes | Fare recalculation (DONE3->DONE4 etc.), 16(a) item 2d | Can be $1,000+ fare increase |
| Downgrade cabin | Not in Rule 3015; Practice: yes | $125 (Practice) | No refund of fare difference |
| Cancel entire ticket (pre-departure) | Yes | Forfeit 5% (business/first) or 10% (economy), 16(b) item 1 | Fare refund minus the forfeit |
| Cancel entire ticket (mid-trip) | Yes | Same forfeit, 16(b) item 3 | Fare paid minus fare for transportation used minus forfeit; often $0 in practice |
| Get re-upgraded after involuntary downgrade | Yes, if D-class available | No rule fee (date or carrier change) | May require date or carrier change |
| Lock the base fare | Fly first segment | $0 (cost of first flight taxes only) | Must fly within booking period |

---

## 10. Key Contacts for Mid-Trip Changes

| Contact | Number | Hours |
|---------|--------|-------|
| **AA RTW Desk (US toll-free)** | +1-800-247-3247 | Mon-Fri 0700-2230 CT |
| **AA RTW Desk (international)** | +1-817-267-1151 | Same hours |
| **AA RTW Desk (weekend)** | Same numbers | Sat-Sun 0700-2000 CT |
| **Skype** | Can call US toll-free numbers for free | Use for international calls |

**Budget 30-60 minutes per call.** The SABRE system is slow for RTW ticket modifications.

---

## FlyerTalk Source Threads

| Thread | Topic | Key Contributors |
|--------|-------|-----------------|
| [#2008084](https://www.flyertalk.com/forum/oneworld/2008084-oneworld-explorer-user-guide.html) | Master User Guide (60+ pages) | Dr. HFH, dutch_122, dvs7310 |
| [#1417740](https://www.flyertalk.com/forum/oneworld/1417740-point-origin-return-question.html) | Origin/return, dropping last segment | Dr. HFH and others |
| [#2146157](https://www.flyertalk.com/forum/oneworld/2146157-checked-luggage-rtw-ticket.html) | Checked luggage on RTW | Community |
| [#2183904](https://www.flyertalk.com/forum/oneworld/2183904-rtw-ticket-cancellation-refund.html) | Cancellation and refunds | Community |
| [#2170176](https://www.flyertalk.com/forum/oneworld/2170176-rtw-oneworld-downgraded-one-flight-possible-re-upgrade.html) | Downgrade and re-upgrade | Community |
| [#1594089](https://www.flyertalk.com/forum/travelbuzz/1594089-can-you-choose-not-fly-segments-multi-flight-airline-ticket.html) | Skipping segments on multi-flight tickets | Community |
