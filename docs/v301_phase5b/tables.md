# Restricted synthetic Case B · Certified results

P1 generic, P2 dedicated, P3 strictly mixed. OTD in vehicles, BD in vehicle-days, PRE in normalized units. Inventory at T in units. Budget share is a fraction. Capacity k applies to processing on day 0.

## Table 1. [Analytical and MILP verification of worst-case on-time delivery](table1.csv)

| k | policy | analytical | certified | replay | delta | result |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | P1 | 0 | 0 | 0 | 0 | PASS |
| 0 | P2 | 2 | 2 | 2 | 0 | PASS |
| 0 | P3 | 1 | 1 | 1 | 0 | PASS |
| 0 | OPEN | 2 | 2 | 2 | 0 | PASS |
| 1 | P1 | 1 | 1 | 1 | 0 | PASS |
| 1 | P2 | 2 | 2 | 2 | 0 | PASS |
| 1 | P3 | 2 | 2 | 2 | 0 | PASS |
| 1 | OPEN | 2 | 2 | 2 | 0 | PASS |
| 2 | P1 | 2 | 2 | 2 | 0 | PASS |
| 2 | P2 | 2 | 2 | 2 | 0 | PASS |
| 2 | P3 | 3 | 3 | 3 | 0 | PASS |
| 2 | OPEN | 3 | 3 | 3 | 0 | PASS |
| 3 | P1 | 3 | 3 | 3 | 0 | PASS |
| 3 | P2 | 2 | 2 | 2 | 0 | PASS |
| 3 | P3 | 3 | 3 | 3 | 0 | PASS |
| 3 | OPEN | 3 | 3 | 3 | 0 | PASS |
| 4 | P1 | 4 | 4 | 4 | 0 | PASS |
| 4 | P2 | 2 | 2 | 2 | 0 | PASS |
| 4 | P3 | 3 | 3 | 3 | 0 | PASS |
| 4 | OPEN | 4 | 4 | 4 | 0 | PASS |

## Table 2. [Lexicographic comparison of inventory policies](table2.csv)

| k | policy | OTD | BD | PRE |
| --- | --- | --- | --- | --- |
| 0 | P1 | 0 | 28 | 5.0 |
| 0 | P2 | 2 | 26 | 7.0 |
| 0 | P3 | 1 | 27 | 6.0 |
| 0 | OPEN | 2 | 26 | 7.0 |
| 1 | P1 | 1 | 27 | 5.0 |
| 1 | P2 | 2 | 26 | 7.0 |
| 1 | P3 | 2 | 26 | 6.0 |
| 1 | OPEN | 2 | 26 | 6.0 |
| 2 | P1 | 2 | 26 | 5.0 |
| 2 | P2 | 2 | 26 | 7.0 |
| 2 | P3 | 3 | 25 | 6.0 |
| 2 | OPEN | 3 | 25 | 6.0 |
| 3 | P1 | 3 | 25 | 5.0 |
| 3 | P2 | 2 | 26 | 7.0 |
| 3 | P3 | 3 | 25 | 5.5 |
| 3 | OPEN | 3 | 25 | 5.0 |
| 4 | P1 | 4 | 24 | 5.0 |
| 4 | P2 | 2 | 26 | 7.0 |
| 4 | P3 | 3 | 25 | 5.5 |
| 4 | OPEN | 4 | 24 | 5.0 |

## Table 3. [Optimal inventory composition across post-disruption processing capacities](table3.csv)

| k | policy | location | G | M_A | M_B | BUY | SHIP | MAKE | held_unit_days | purchase | processing | transport | holding | cost | budget_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | P1 | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |
| 0 | P2 | T | 0 | 2 | 2 | 4 | 4 | 4 | 0 | 4.0 | 2.0 | 1.0 | 0.0 | 7.0 | 0.875 |
| 0 | P3 | T | 2 | 1 | 1 | 4 | 4 | 2 | 0 | 4.0 | 1.0 | 1.0 | 0.0 | 6.0 | 0.75 |
| 0 | OPEN | T | 0 | 2 | 2 | 4 | 4 | 4 | 0 | 4.0 | 2.0 | 1.0 | 0.0 | 7.0 | 0.875 |
| 1 | P1 | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |
| 1 | P2 | T | 0 | 2 | 2 | 4 | 4 | 4 | 0 | 4.0 | 2.0 | 1.0 | 0.0 | 7.0 | 0.875 |
| 1 | P3 | T | 2 | 1 | 1 | 4 | 4 | 2 | 0 | 4.0 | 1.0 | 1.0 | 0.0 | 6.0 | 0.75 |
| 1 | OPEN | T | 2 | 1 | 1 | 4 | 4 | 2 | 0 | 4.0 | 1.0 | 1.0 | 0.0 | 6.0 | 0.75 |
| 2 | P1 | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |
| 2 | P2 | T | 0 | 2 | 2 | 4 | 4 | 4 | 0 | 4.0 | 2.0 | 1.0 | 0.0 | 7.0 | 0.875 |
| 2 | P3 | T | 2 | 1 | 1 | 4 | 4 | 2 | 0 | 4.0 | 1.0 | 1.0 | 0.0 | 6.0 | 0.75 |
| 2 | OPEN | T | 2 | 1 | 1 | 4 | 4 | 2 | 0 | 4.0 | 1.0 | 1.0 | 0.0 | 6.0 | 0.75 |
| 3 | P1 | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |
| 3 | P2 | T | 0 | 2 | 2 | 4 | 4 | 4 | 0 | 4.0 | 2.0 | 1.0 | 0.0 | 7.0 | 0.875 |
| 3 | P3 | T | 3 | 1 | 0 | 4 | 4 | 1 | 0 | 4.0 | 0.5 | 1.0 | 0.0 | 5.5 | 0.6875 |
| 3 | OPEN | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |
| 4 | P1 | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |
| 4 | P2 | T | 0 | 2 | 2 | 4 | 4 | 4 | 0 | 4.0 | 2.0 | 1.0 | 0.0 | 7.0 | 0.875 |
| 4 | P3 | T | 3 | 1 | 0 | 4 | 4 | 1 | 0 | 4.0 | 0.5 | 1.0 | 0.0 | 5.5 | 0.6875 |
| 4 | OPEN | T | 4 | 0 | 0 | 4 | 4 | 0 | 0 | 4.0 | 0.0 | 1.0 | 0.0 | 5.0 | 0.625 |

## Table 4. [Incremental value of mixed inventory](table4.csv)

| k | best_pure | delta_mix | delta_open |
| --- | --- | --- | --- |
| 0 | 2 | -1 | 0 |
| 1 | 2 | 0 | 0 |
| 2 | 2 | 1 | 1 |
| 3 | 3 | 0 | 0 |
| 4 | 4 | -1 | 0 |

## Table 5. [Inventory policy ties and tie-breaking across objective levels](table5.csv)

| k | L1 | L2 | L3 |
| --- | --- | --- | --- |
| 0 | P2 | P2 | P2 |
| 1 | P2 + P3 | P2 + P3 | P3 |
| 2 | P3 | P3 | P3 |
| 3 | P1 + P3 | P1 + P3 | P1 |
| 4 | P1 | P1 | P1 |
