---
description: Airport continent/TC lookup
allowed-tools: Bash
argument-hint: [one or more 3-letter IATA codes]
model: haiku
---

Look up the continent and IATA tariff conference for one or more airports. The user invoked `/rtw-lookup` with: `$ARGUMENTS`.

## Action

If `$ARGUMENTS` is empty, ask for at least one 3-letter IATA code.

Otherwise, pass the codes straight to the CLI — it accepts multiple codes as positional args:

```bash
python3 -m rtw continent $ARGUMENTS
```

Let the CLI's table output speak for itself.

## Reminder of vocabulary

If the user seems unfamiliar with the codes the CLI returns, briefly note:
- **TC1** — Americas
- **TC2** — Europe, Africa, Middle East
- **TC3** — Asia, Pacific (SWP = South West Pacific sub-area)
- **Continent** — the Rule 3015 continent grouping (not strictly geographic; e.g. Egypt = EU_ME, Guam = Asia)

The continent count is what matters for ticket type validity (DONE4 = 4 continents, DONE3 = 3, etc.).
