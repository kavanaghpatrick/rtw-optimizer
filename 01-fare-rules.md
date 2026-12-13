# oneworld Explorer fare rules: a plain-language guide to Rule 3015

This guide restates the oneworld Explorer fare rule, RWR2 Rule 3015 as filed on 27 February 2026, in plain words. It follows the filing paragraph by paragraph.

The filing is the authority, not this guide. The PDF is `docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf`, with a text copy next to it (`.txt`). Where this guide and the filing differ, the filing wins. The machine-readable version, holding the exact text of every paragraph and the validator rules that check it, is `rtw/data/rule3015_2026.yaml`.

Cite the filing by its own paragraph ids: `Rule 3015 4(h)`, or several at once, `Rule 3015 4(c), 4(d)`. Sub-items are cited by their paragraph (the USA exception is part of 4(f)). Older material in this repo used a different numbering taken from an earlier version of this guide; that numbering no longer exists.

---

## 0 Application and other conditions

The fare covers first, business and economy round-the-world and open-jaw travel on services operated by these 16 airlines:

| Code | Airline | Code | Airline |
|------|---------|------|---------|
| AA | American Airlines | MH | Malaysia Airlines |
| AS | Alaska Airlines | NU | Japan Transocean Air |
| AT | Royal Air Maroc | QF | Qantas |
| AY | Finnair | QR | Qatar Airways |
| BA | British Airways | RJ | Royal Jordanian |
| CX | Cathay Pacific | UL | SriLankan Airlines |
| FJ | Fiji Airways | WY | Oman Air |
| IB | Iberia | JL | Japan Airlines |

Carriers limit how many seats they sell at this fare, so it will not be available on every flight. The ticket must be bought before the journey starts.

The price depends on two things: the highest cabin travelled, and the number of continents in the trip. The continent of origin counts, and so does any continent the trip passes through.

| Continents | Economy | Business | First |
|:---:|:---:|:---:|:---:|
| 3 | LONE3 | IONE3 or DONE3 | AONE3 |
| 4 | LONE4 | DONE4 | AONE4 |
| 5 | LONE5 | DONE5 | AONE5 |
| 6 | LONE6 | DONE6 | AONE6 |

IONE3 is offered from some markets only.

Travel between the South West Pacific and Europe/Middle East on a single flight number, or by surface, counts as travelling via Asia. The filing's examples are London to Sydney, Melbourne or Perth, and Doha to Adelaide, Auckland, Canberra, Melbourne, Perth or Sydney. All three continents (South West Pacific, Asia, Europe/Middle East) are counted.

There are six continents, in three tariff conferences (TC):

| TC | Continents |
|----|-----------|
| TC1 | North America, South America |
| TC2 | Europe/Middle East, Africa |
| TC3 | Asia, South West Pacific |

The filing adds these definitions:

- Europe/Middle East has two zones. Europe includes Algeria, Morocco, Russia west of the Urals and Tunisia. Middle East includes Egypt, Libya and Sudan.
- Asia includes Kazakhstan, Kyrgyzstan, Russia east of the Urals, Tajikistan, Turkmenistan and Uzbekistan.
- North America includes the Caribbean, Central America and Panama.

The filing names nothing else, so the tool follows the IATA area map for places it does not mention (see Interpretations).

The baggage allowance is two checked pieces of 23 kg each; individual carriers may allow more. Passenger expenses are "not permitted". Fare amounts are not in the rule; they are filed in the reservation systems.

## 4 Flight application and routings

The fare applies only on flights of the 16 airlines listed under paragraph 0.

### 4(a) Oceans

The trip must cross both the Atlantic and the Pacific, and each ocean only once.

### 4(b) Direction

Travel must keep going in one direction between TC1, TC2 and TC3, eastbound or westbound. Going back and forth inside a continent is allowed, with one exception: no backtracking between Hawaii and other points in North America.

### 4(c) Where the trip starts and ends

A trip may start anywhere a fare is published and must end at the same point. The exception is an origin-destination surface segment, which is allowed only:

- within the country of origin
- within the Middle East
- between the United States and Canada
- between Hong Kong and China
- between Malaysia and Singapore
- within Africa
- between the Maldives and Sri Lanka or India

So a trip may leave from London and come home to Manchester, or start with a train from Edinburgh to London, because both ends are in the country of origin.

### 4(d) Not via the origin

The trip may not pass through the point of origin along the way.

### 4(e) Intercontinental departures and arrivals

Each continent allows one intercontinental departure and one intercontinental arrival, with these exceptions:

1. North America allows two.
2. Asia allows two.
3. Europe/Middle East allows two for travel to, from or via Africa. If the trip goes to and from Europe in both directions, it may not include Mauritius or South Africa.

Africa, South America and the South West Pacific have no exception, so each can be entered and left only once.

### 4(f) The country of origin

The trip may have only one international departure from, and one international arrival into, the country of origin. For a trip starting in the USA, two are allowed when one arrival and departure is a transfer without a stopover. Travel between the USA and Canada does not count as international. No country may have more than four international transfers.

### 4(g) Surface sectors

Surface sectors along the way are allowed, at the passenger's own expense. Surface sectors across an ocean between TC1 and TC2, or between TC1 and TC3, are not allowed. The exception is a trip starting in the South West Pacific, which may use one such ocean surface sector.

### 4(h) Number of segments

The whole trip must have at least 3 and at most 16 segments. Surface segments between any two airports count toward the 16, including a change of airport in the same city (arriving at Narita and leaving from Haneda, for example).

Flights within each continent are limited:

| Continent | Flights within the continent |
|-----------|:---:|
| Africa | 4 |
| Asia | 4 |
| Europe/Middle East | 4 |
| North America | 6 |
| South America | 4 |
| South West Pacific | 4 |

These limits count flights only. A surface sector uses one of the 16 segments but not one of these.

### 4(i) City pairs

The same city pair may not be flown twice in the same direction. Tokyo to Taipei and later Taipei to Tokyo is fine; Tokyo to Taipei twice is not.

### 4(j) Codeshares and affiliated airlines

A flight sold under the code of one of the 16 airlines and operated by one of them is allowed. Other codeshares are not, except Qantas flights operated by Jetstar (JQ) and Qantas flights operated by Alliance Airlines (QQ).

These affiliated airlines may also be used:

| Airline | Affiliates |
|---------|-----------|
| Alaska Airlines | Horizon Air, SkyWest Airlines |
| American Airlines | American Eagle (operated by Envoy Air, Piedmont Airlines, PSA Airlines, Republic Airways, SkyWest Airlines) |
| British Airways | BA CityFlyer, BA Euroflyer |
| Fiji Airways | Fiji Link |
| Finnair | Nordic Regional Airlines |
| Iberia | Air Nostrum, Iberia Express |
| Japan Airlines | J-Air, Hokkaido Air System, Japan Air Commuter |
| Qantas | QantasLink operated by Airlink, Eastern Australia, National Jet Systems, Network Aviation, Sunstate Airlines |
| Royal Air Maroc | Royal Air Maroc Express |

Ground transport run by or for British Airways or Qantas cannot be part of the ticket.

### 4(k) USA and Canada coast to coast, and Alaska

Within the USA and Canada, only one nonstop or single-plane transcontinental flight is allowed. A transcontinental flight is one between a state in column A and a state in column B:

| Column A | Column B |
|----------|----------|
| Arizona, California, Nevada, Oregon, Washington | Connecticut, Florida, Georgia, Indiana, Kentucky, Maryland, Massachusetts, Michigan, New Jersey, New York, North Carolina, Ohio, Pennsylvania, South Carolina, Tennessee, Virginia, Washington DC |

Only one flight into Alaska and one flight out of Alaska are allowed.

### 4(l) Within Australia

Only one nonstop or single-plane flight is allowed between the points of each of these four sets:

- Broome (BME) and Brisbane, Melbourne or Sydney
- Darwin (DRW) and Canberra, Melbourne or Sydney
- Karratha (KTA) and Brisbane, Melbourne or Sydney
- Perth (PER) and Brisbane, Canberra, Cairns, Sydney or Melbourne

There is no exception for any origin.

## 5 Reservations and ticketing

### 5(a) Reservations and ticketing deadlines

The first international flight and every flight before it must be reserved before the trip starts. Later segments may be left open-dated.

The ticket must then be issued by these deadlines:

| Reserved | Ticket by |
|----------|-----------|
| 29 or more days before departure | 25 days before departure |
| 8 to 28 days before departure | 3 days after reserving, or 7 days before departure, whichever comes first |
| 7 days or less before departure | 24 hours after booking, and no later than one hour before departure |

The booking must carry the element `OSI YY OW RTW`, or the reservation may be cancelled.

### 5(b) Booking codes

| Carrier and flights | First (AONE) | Business (DONE) | Business (IONE3) | Economy (LONE) |
|---------------------|:---:|:---:|:---:|:---:|
| AA, BA, CX, MH, QF, QR | A | D | I | L |
| AS, AT, FJ, IB, RJ, UL | D | D | I | L |
| AY international flights | D | D | I | L |
| AY domestic flights | Y | Y | Y | L |
| JL international flights | A | D | I | L |
| NU international flights | E | E | E | L |
| JL and NU domestic flights | A | D | I | L |
| WY | A | D | I | L |

Premium economy codes (used with the paragraph 12 surcharge): AA P; BA World Traveller Plus and IB T; CX and QF R; JL and NU E; RJ W.

Where first or business is not offered or not available on a flight, the passenger may travel in a lower cabin, in that cabin's own booking code. If that code is not available either, first-class passengers may book Y, and DONE business passengers may book B (any carrier except AA) or H (on AA). The fare for the highest class used still applies, with no refund for the lower cabin.

For services within the Middle East with no business cabin, business passengers may book and fly in A class on Qatar Airways, if available. This does not apply where business exists but is sold out.

So business on this fare books D on every carrier, AA included, except Finnair domestic (Y) and NU international (E). H on AA and B elsewhere are fallbacks only. A trip may mix cabins this way; it is priced on the highest cabin used.

## 6 Minimum stay

There is no minimum stay, except for fares that start in TC1 (North or South America). For those, the last international sector must start at least 10 days after the first international sector started.

## 7 Maximum stay

Return travel from the last stopover point must start no later than 12 months after departure.

## 8 Stopovers

Stopovers are allowed. The trip needs at least 2, and may have at most 2 in the continent of origin. The filing sets no other stopover limit.

## 9 Transfers

Unlimited online and interline transfers are allowed between the 16 airlines.

## 10 Combinations

Add-ons are not allowed, and the fare cannot be combined with other fares.

## 12 Premium economy surcharges

Economy passengers may fly in the premium economy cabin of AA, CX, IB, JL, NU, QF or RJ, or BA World Traveller Plus, by paying a charge per flight:

| Flights | Charge |
|---------|-------:|
| South West Pacific to Africa, or to Europe/Middle East | USD 1,900 |
| Australia to North America, or to South America | USD 1,700 |
| South West Pacific (other than Australia) to North America, or to South America | USD 1,450 |
| South East Asia to the South Asian subcontinent, or to Japan/Korea | USD 350 |
| Within South East Asia, within Australia, within the South West Pacific (except New Zealand to French Polynesia), within the Middle East | USD 250 |
| New Zealand to French Polynesia | USD 605 |
| French Polynesia to North America, or to South America | USD 845 |
| All other flights | USD 950 |

Book premium economy in P on AA, T on BA and IB, E on JL and NU, R on CX and QF, and W on RJ. The charge shows as a Q amount in the fare calculation after the flight it applies to. Child and infant discounts apply to it.

## 15 Sales restrictions

The ticket must be issued on the stock of AA, AS, AT, AY, BA, CX, FJ, IB, JL, MH, QF, QR, RJ, UL or WY. NU flies on the fare but cannot issue it.

When the trip includes a Qantas-coded flight operated by Jetstar, IB and WY stock cannot be used.

A ticket to, from or via Cuba may not include flights on American Airlines, American Eagle (Envoy Air, Piedmont Airlines, PSA Airlines, Republic Airways, SkyWest Airlines), Alaska Airlines or Horizon Air, because of US government restrictions. AA and AS will not honour such a ticket.

The filing says nothing about which airline flies the first segment. Qatar Airways is a permitted ticket stock like the others. (oneworld's own website currently says a trip cannot begin through Doha on Qatar Airways; see Practical notes.)

## 16 Voluntary changes, rerouting and penalties

The fees below may be waived for the certified death or illness of the passenger, an immediate family member or a travelling companion. Local service fees may apply to any rebooking, rerouting, reissue or refund.

### 16(a) Rebooking and rerouting

Before departure:

- Changes are allowed if the ticketed points stay the same. If the first flight is changed and fares have gone up since the ticket was issued, the difference is charged. If fares have gone down, nothing is refunded.
- Changing ticketed points costs USD 125 per transaction, plus the fare difference if fares have gone up. Nothing is refunded if they have gone down.

After departure:

- Changes are allowed if the ticketed points stay the same.
- Changing ticketed points costs USD 125 per transaction.
- A no-show must be rebooked, at USD 125.
- If a reroute adds continents, the ticket is recalculated and may be reissued at any Explorer fare whose rules the new trip meets (the rules on using it after travel has started are set aside). The rerouting fee applies when the new fare is the same or lower. Nothing is refunded. A higher fare is handled as an upgrade under 16(c).

### 16(b) Cancellations and refunds

- After the ticket is issued, cancelling or not showing up forfeits 10% of the fare on economy, and 5% on business or first.
- If a visa or entry permit is refused, the fare is refunded in full on proof from the authority.
- A partly used ticket refunds the fare paid minus the fare for the travel used, less the fee above.
- Tickets sold in Venezuela must be refunded through the original issuing office there.

### 16(c) Upgrading

- Economy can be upgraded to a higher-tier Explorer fare, or to business or first, without a fee. Business can go to a higher tier or to first, and first to a higher tier, also without a fee.
- Upgrading single flights to business or first is not allowed.
- The fare may at any time be used as credit toward a higher fare from the point of origin, if that fare's conditions are met, with no fee. Reissued tickets are endorsed `NON REF/ XXX`, where XXX is the Explorer fare basis, and the original non-refundable amount stays non-refundable. If the upgraded ticket is later cancelled, the original fee applies.

## 18 Ticket endorsements

### 18(a) Fare basis codes

First AONE, business IONE3 or DONE, economy LONE, followed by the number of continents.

### 18(b) Endorsement

The original and any reissued ticket must carry "Valid on oneworld only / non ref" in the endorsement box.

## 19 Children

- An accompanied child aged 2 to 11 pays 75% of the fare (fare basis plus CH).
- An infant under 2 without a seat pays 10% (fare basis plus IN).
- If an infant turns 2 during the trip, a child ticket must be bought for the whole journey.
- For travel starting in Russia, an infant must have a seat: a child fare is required for the whole journey.
- Unaccompanied children are not accepted on this fare.

## 20, 21, 22 Discounts

No tour conductor discounts (20), no agent discounts (21), and no other discounts (22).

## 26 Group travel

Groups may use the fare in business or economy only. A group needs at least 10 passengers, with a maximum of 30 in economy or 15 in business, and must travel together for the whole trip. There are no eligibility or documentation requirements. Names cannot be changed or added after the ticketing deadline. The ticketing carrier's group policy applies, and group booking codes are I for business and G for economy.

---

## Not in the filing

Earlier versions of this guide, and of the tool, stated limits that the 27 February 2026 filing does not contain. None of these is a rule:

- A limit on stopovers in each direction in the country of origin. Paragraph 8 has only the two limits above.
- A cap on how many times one city may be visited. 4(i) only stops the same city pair being flown twice in the same direction.
- A ban on coming back into the country of origin in the middle of the trip. What the filing limits is passing through the origin point itself (4(d)) and the international departures and arrivals of the origin country (4(f)).
- A ban on starting with a surface segment. 4(c) allows one within the country of origin.
- A 10-day minimum stay for every origin. Paragraph 6 applies it to TC1 origins only.
- A 365-day maximum. Paragraph 7 says 12 months.
- Surface sectors counting toward the per-continent flight limits. 4(h) counts them toward the 16 only.
- Any rule about which airline flies the first segment.
- AA business booking in H. AA books D like the other carriers; H is only its fallback (5(b)).
- Any doubt about Iberia Express, which 4(j) lists as an Iberia affiliate.
- A mileage limit. The fare is priced by continents and has none (the separate Global Explorer product is mileage-based).
- The 2023 filing's limit on Qantas flights within the USA, and its exception to 4(l) for trips starting in Perth or New Zealand. Both were removed in 2026.

## Practical notes (not fare rules)

These come from first-party sources other than the filing. They describe how to book, not what the fare allows.

- Reservation systems do not price this fare automatically in Amadeus or Galileo, so the agent has to name the fare. The Qantas fare-products card lists "Auto-pricing available: No" for Amadeus and Galileo and "Yes" for Sabre. The Qantas quick-reference card gives the entries: display the fares with `FQDSYDSYD/VRW/10APR` and price with `FXP/S2RW/A-LONE4` in Amadeus, where "'2' refers to the 1st flight sector in the itinerary" and the fare basis is the ticket's own; `FQ@LONE4` in Galileo; `WPRW` in Sabre. Source: Qantas, `docs/first-party/qantas-oneworld-fare-products.pdf` and `docs/first-party/qantas-oneworld-quick-reference-guide.pdf`. Both cards are older than the 2026 filing (their carrier lists include airlines that have since left oneworld), so use them for these entries only, never for the rules.
- oneworld's Round the World page says, in its FAQ "Where Can I Fly With Round The World?": "Currently, it is not possible to begin your itinerary through Doha Hamad International Airport (DOH) through oneworld member Qatar Airways." Source: https://www.oneworld.com/round-the-world (checked 13 December 2026). This is not in the fare rule, so the tool warns when a trip starts on Qatar Airways but does not reject it.
- The validator's practical checks, which warn but never fail a ticket, are listed with their sources under `practical_checks` in `rtw/data/rule3015_2026.yaml`.

## Interpretations

Where the text allows more than one reading, the tool uses these. Each is recorded, with its evidence, under `interpretations` in `rtw/data/rule3015_2026.yaml`.

- 4(l): the four Australian sets are separate, one flight allowed in each. Broome and Karratha are different sets, and no origin is exempt.
- 0: surface travel between the South West Pacific and Europe/Middle East adds Asia, exactly as a single flight number does.
- 4(h): surface sectors, including airport changes, count toward the 16 segments but not toward the per-continent flight limits.
- 4(c) with 4(h): an origin-destination surface segment gives the same counts and verdict whether it is entered as a surface segment or as an open jaw. The text supports counting it toward the 16, since 4(c) calls it a surface segment. It never counts toward a per-continent flight limit.
- 4(k): a flight within Alaska is neither a flight to Alaska nor a flight from Alaska.
- 4(a) with 4(g): the one ocean surface sector allowed for a South West Pacific origin counts as that ocean's crossing.
- 4(d): travel via the origin point is a violation. The USA exception belongs to 4(f) and does not lift 4(d).
- 6: the minimum stay applies to TC1 origins only, measured from the start of the first international sector to the start of the last. The Qantas fare-products card says the same ("Originating the Americas: 10 days. All other: none").
- 7: 12 months means 12 calendar months (the same date a year later), not 365 days.
- 15: the stock list, the Jetstar stock exception and the Cuba restriction are all checked.
- 0: Guyana, Suriname and French Guiana are counted as South America. The filing does not name them.
- 0: Yekaterinburg (SVX), Chelyabinsk (CEK) and Vorkuta (VKT) are kept in Europe/Middle East as current behaviour, an interpretation kept from earlier releases. The filing says only "Russia west of the Urals" and "Russia east of the Urals", the IATA First Schedule uses the same words, and neither names these cities. Other Russian airports are split at 60 degrees east.
- 0: Guam, the Marshall Islands, Micronesia, the Northern Mariana Islands and Palau are counted as Asia, following the IATA area map.
- 4(e): in item 3, "Europe" means the Europe zone, so a Middle East connection does not bring in the South Africa and Mauritius ban.
- 8: the filing does not define a stopover. The tool uses the usual meaning, a stay of more than 24 hours. When an itinerary gives arrival and departure times, or dates far enough apart to prove it, the timing decides; otherwise each segment's stopover or transit label does. A label that contradicts the timing gets a warning.
- 8: an older Qantas quick-reference card adds a limit of one stopover in each direction in the country of origin. The 2026 filing does not have it, and the card lists airlines that have since left oneworld, so the limit is not applied.

## Sources

- oneworld Explorer RWR2 Rule 3015, filed 27 February 2026: `docs/first-party/oneworld-explorer-rule3015-2026-02-27.pdf` (MD5 614f6354fc830616487bd9b86d80afee) and its text copy `docs/first-party/oneworld-explorer-rule3015-2026-02-27.txt`. This replaces the earlier filing, which has been removed from the repo.
- Qantas, oneworld fare products card and oneworld Explorer quick-reference guide (`docs/first-party/`), used only for the practical notes and the interpretations that cite them.
