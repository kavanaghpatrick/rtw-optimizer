# First-Party GDS Entries for oneworld Explorer RTW Fares

**Date**: 2026-07-20 (rule statements re-checked against the 27 FEB 2026 filing on 2026-12-13)
**Tier**: first-party. GDS entry syntax comes from carrier-published agent material; every fare-rule statement comes from the oneworld Explorer Rule 3015 filing dated 27 FEB 2026 and is cited by its paragraph id.
**Sources**: Carrier- and alliance-published agent reference material (PDFs preserved in `docs/first-party/`). This document supersedes `kb-gds-segment-stitching.md` for anything concerning GDS *entry syntax* — that older doc reverse-documents `rtw/booking.py` and cites FlyerTalk, so it is **not** an independent source.

This is the reference for how a oneworld Explorer (OWE) round-the-world fare is **displayed and priced** in the GDS. Every command below is quoted verbatim from a carrier or alliance publication, not inferred. Where a required PNR-build step is *not* covered by a first-party source, it is listed explicitly under "Not first-party confirmed" so it is never mistaken for verified syntax.

## Provenance

| File (`docs/first-party/`) | Publisher | What it establishes |
|---|---|---|
| `oneworld-explorer-rule3015-2026-02-27.pdf` | oneworld alliance | **The rule.** Rule 3015 as filed 27 FEB 2026: fare basis table (0), reservations, OSI and ticketing deadlines (5(a)), booking codes and fallback (5(b)), endorsements (18) |
| `qantas-oneworld-quick-reference-guide.pdf` | Qantas (oneworld carrier) | Amadeus/Galileo/Sabre command table: display availability, display RTW fare, **quote RTW fare** |
| `qantas-oneworld-fare-products.pdf` | Qantas | Fare basis codes per cabin; Amadeus/Galileo/Sabre quote entries; **"Auto-pricing available: No"** |
| `qantas-global-explorer-31Mar21.pdf` | Qantas | Global Explorer fare rule (sibling product, not Rule 3015; endorsement + validating-carrier guidance) |

The 2023 oneworld Rule 3015 PDF that used to sit in this folder is superseded by the 27 FEB 2026 filing and was removed. The Qantas cards are used here for GDS command syntax only; where they restate rule content, the 2026 filing wins.

Amadeus **Service Hub** (`servicehub.amadeus.com`) solution pages were cited by automated research but are **auth-gated (HTTP 403)** — they could not be independently read and are treated as *unverified*.

## Amadeus GDS entries (verbatim, from the Qantas oneworld clue card)

```
Display availability   AN*O25AUGSYDLAX
Display RTW fare        FQDSYDSYD/VRW/10APR
Quote / price RTW       FXP/S2RW/A-LONE4
```

From the fare-products card (shows the fare-owner qualifier and the Circle variant):

```
Display RTW    FQDLHRLHR/VRW/ABA/1FEB      (/A BA = restrict to fare owner BA)
Quote RTW      FXP/S2RW/L-LGLOB26          (Global Explorer, /L- override form)
Display Circle FQDLHRLHR/VCT/ABA/1FEB      (VCT = Circle global indicator)
Quote Circle   FXP/S2CT/L-LCIR22
```

**Anatomy of the pricing entry `FXP/S2RW/A-LONE4`:**
- `FXP` — price the itinerary and store the TST.
- `/S2RW` — apply the **`RW` (round-the-world) global indicator** to a segment. The card states verbatim: *"'2' refers to the 1st flight sector in the itinerary."* The number is the PNR line/tattoo of the **first flown segment** (surface sectors count in numbering), **not** a literal `2`.
- `/A-LONE4` — force the OWE **fare basis**. `/A-` is the *guaranteed* form used for oneworld Explorer (`ONE` fares). Global Explorer / Circle use `/L-` (override). Substitute the actual ticket's fare basis (`DONE4`, `AONE3`, …).

**Cross-GDS equivalents** (from the same cards, for reference):

| | Amadeus | Galileo | Sabre/Abacus |
|---|---|---|---|
| Display RTW | `FQDSYDSYD/VRW/10APR` | `FQSYD10APRSYD/QF-RTW` | `FQSYDSYD10APRRW-QF` |
| Quote RTW | `FXP/S2RW/A-LONE4` | `FQ@LONE4` | `WPRW` |

## Root cause: auto-pricing does not work

The Qantas fare-products card states **"Auto-pricing available: No"** for these fare products. This is the first-party explanation for why a bare `FXP` does not produce an RTW ticket: it invokes auto-pricing, which for an OWE itinerary either fails or returns the cheapest published fare — never the RTW fare. The RTW identity comes **only** from the explicit `/S{N}RW` global indicator plus the forced `/A-{fare basis}`. (Rule 3015 0 itself only says "Fares: Refer GDS.")

## Fare basis codes (Rule 3015 0, 18(a))

The fare basis follows the class purchased (leading letter) and the number of continents (trailing digit), Rule 3015 0. It is the tool's `TicketType` value verbatim:

| Continents | Economy | Business | First |
|---|---|---|---|
| 3 | LONE3 | IONE3* / DONE3 | AONE3 |
| 4 | LONE4 | DONE4 | AONE4 |
| 5 | LONE5 | DONE5 | AONE5 |
| 6 | LONE6 | DONE6 | AONE6 |

`* IONE3` = business 3-continent, "offered from select markets only" (Rule 3015 0). The fare charged is set by the highest class travelled and the number of continents, including the continent of origin and continents transited (Rule 3015 0). Child and infant tickets add `CH` / `IN` to the base fare code (Rule 3015 19). See also `fares.db`, which files `DONE4` etc. as `fare_basis` with `booking_class = D`.

## Booking codes (RBD) and fallback (Rule 3015 5(b))

The business (DONE*) booking code is **D** on every carrier except two cases: NU international flights book **E**, and AY domestic flights book **Y**. AA business is D, not H. The full 5(b) table:

| Carrier | First | Business (DONE*) | IONE3 | Economy |
|---|---|---|---|---|
| AA BA CX MH QF QR | A | D | I | L |
| AS AT FJ IB RJ UL | D | D | I | L |
| AY international | D | D | I | L |
| AY domestic | Y | Y | Y | L |
| JL international | A | D | I | L |
| NU international | E | E | E | L |
| JL NU domestic | A | D | I | L |
| WY | A | D | I | L |

Premium-economy codes for the Rule 3015 12 surcharge: AA P, BA World Traveller Plus T, IB T, CX/QF R, JL/NU E, RJ W.

The fallback is a chain, verbatim from 5(b):

> "For flights where First or Business Class is not offered or available, passengers may travel in a lower class, in the applicable booking code for that lower class."
>
> "Where the applicable booking class for the lower class is not available, passengers travelling on First Class fares may book Y Class.
> Passengers travelling on DONE\* Business Class fares may book B Class (except AA) or H Class on AA."
>
> "The fare for the highest class used applies, without compensation."

So for a DONE ticket: D first; if business is not offered or not available, the economy code L; if L is not available either, B (or H on AA). B and H are therefore fallbacks below L, not alternative business codes. One exception (also 5(b)): within the Middle East, where QR offers no business class, business passengers may book A on QR; this does not apply where business exists but is sold out.

This corroborates `rtw/data/carriers.yaml` (`rtw_fallback_class: B`, AA `= H`) as the last step of the chain.

## Reservations and ticketing (Rule 3015 5(a))

- "Reservations for the first international flight and all preceding flights must be made prior to departure. Subsequent segments may be open-dated."
- Ticketing deadlines: reservations made 29+ days before departure must be ticketed 25 days before departure; 28 to 8 days before, within 3 days of reservation or 7 days before departure, whichever comes first; 7 days or less before, within 24 hours of booking and no later than one hour before departure.
- "OSI YY OW RTW to be inserted into PNR to avoid reservation cancellation."

## Ticket endorsement (Rule 3015 18(a), 18(b))

Endorsement text, verbatim from 18(b):

> "The original and reissued ticket must be annotated Valid on oneworld only / non ref in the endorsement box."

The correct endorsement string is therefore **`VALID ON ONEWORLD ONLY / NON REF`**. Fare-basis references for endorsements, 18(a): First `AONE*`, Business `IONE3/DONE*`, Economy `LONE*`.

A second endorsement applies only when the Explorer fare is used as credit towards a higher fare (Rule 3015 16(c), item 5): "Reissued tickets must be endorsed --NON REF/ XXX-- (XXX equals oneworld Explorer fare basis code)".

## Not first-party confirmed (require live-terminal / agent confirmation)

The clue cards cover fare **display and pricing** only. The following PNR-build mechanics are standard Amadeus but their **entry syntax** was **not** found in any first-party source (only in auth-gated / unverified references). They must be confirmed by an agent on a live Amadeus terminal before being trusted or emitted as tool output:

- Long-sell segment entry format (`SS…`)
- Surface sector entry (`SIARNK` vs bare `ARNK`)
- OSI entry format (`OS YY …`). The **content** is first-party: Rule 3015 5(a) requires "OSI YY OW RTW" in the PNR. Only the keystrokes are unconfirmed.
- Validating/plating carrier element (`FV…`) and the `/R,VC-` pricing qualifier
- Diagnostic/quote-only pricing (`FXX`), TST display (`TQT`), fare selection (`FXT`)
- Tour code (`FT`) — OWE is a published fare; a tour code is likely not required

## Implications for `rtw/booking.py`

1. **Replace bare `FXP`** with `FXP/S{N}RW/A-{fare_basis}` where `{N}` is the first flown segment's line number and `{fare_basis}` is `ticket.type.value`. This is the single change that makes the output an RTW ticket.
2. Keep `FQD…/VRW` (the `/VRW` global-indicator qualifier is first-party correct); match the first-party date form (`/1FEB`, no `/D`).
3. Emit the endorsement `VALID ON ONEWORLD ONLY / NON REF` (Rule 3015 18(b)).
4. Tell the agent to add the OSI text `OW RTW` for YY (Rule 3015 5(a)), and show the 5(a) ticketing deadline.
5. Book the 5(b) code for the fare's cabin and carrier (A/D/E/I/L/Y as tabled above), with the 5(b) fallback chain, rather than D everywhere.
6. **Omit** the "not first-party confirmed" PNR-build lines until an agent confirms their syntax, rather than emitting plausible-but-unverified commands an agent might type.
