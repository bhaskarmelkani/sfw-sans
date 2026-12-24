# Test report

Font shaped with HarfBuzz on `data/test.txt` (held out from training).

| section | sentences | swear words | caught | false alarms | tier right (of caught) |
|---|---|---|---|---|---|
| en-plain | 27 | 27 | 27 | 0 | 27/27 |
| en-evasion | 22 | 22 | 21 | 0 | 21/21 |
| en-clean | 26 | 0 | 0 | 0 | 0/0 |
| es-plain | 28 | 28 | 28 | 0 | 27/28 |
| es-evasion | 17 | 17 | 17 | 0 | 17/17 |
| es-clean | 22 | 0 | 0 | 0 | 0/0 |
| **total** | 142 | 94 | 93 | 0 | 92/93 |

Recall 98.9%, precision 100.0%, tier accuracy 98.9%.

## Missed (1)
- mothafucka  [mothafucka]

## False alarms (0)
- none

## Wrong tier (1)
- eres un puto inútil  [puto: wanted a, got m]

