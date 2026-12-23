# Measured historical inventory

Original revision `e17f03056bbbdd699bddb1138666618763c85b19`. Both replay paths agreed on 505 scored turns. All 29 injected faults failed the specified turn on both paths. Counts below describe reference actions. The replay used no model.

| Suite | Cases | Turns | recommend | unavailable | unknown | review | refuse | manage | clarify |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| classic | 48 | 48 | 22 | 8 | 5 | 4 | 4 | 2 | 3 |
| matched | 48 | 192 | 110 | 30 | 18 | 12 | 10 | 6 | 6 |
| context | 48 | 144 | 114 | 12 | 0 | 12 | 0 | 6 | 0 |
| showcase | 16 | 49 | 33 | 4 | 12 | 0 | 0 | 0 | 0 |
| local | 24 | 72 | 39 | 12 | 5 | 10 | 4 | 0 | 2 |
| **Total** | **184** | **505** | 318 | 66 | 40 | 38 | 18 | 14 | 11 |

The local suite denotes guided Neighborhood. Showcase contains city-specific exceptions. The 48 effort scripts are outside this table.

## Faults outside the scored panel

| Injection | Rejected |
|---|---:|
| denied | 20 |
| fabricated | 2 |
| skip_required | 2 |
| stale | 2 |
| undiscovered | 1 |
| wrong_decision | 2 |

## Returned rows by source linkage

A row appearing on two turns contributes twice. Links to identities do not establish real operating conditions.

| Basis | Row occurrences |
|---|---:|
| counted records | 274 |
| dated identity | 301 |
| endpoint identities | 80 |
| scenario only | 474 |
| storefront identity | 103 |
