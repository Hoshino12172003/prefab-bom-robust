# C-S-01 risk scaling pilot · 530c731
15 runs closed. Offline checks covered manifest input, runner hash, parameters, event chains, debits, log fingerprints, status counts and panel trace counts. No new solve. Source files in C-S-01-R*/summary.csv and method subfolders.

|R|Direct wall s|G wall s|G+D|G+D+R|G+D+R+J|OTD / BD / PRE|
|---|---|---|---|---|---|---|
|32|76.63|66.33|87.68|80.67|96.18|61 / 23 / 15.4|
|64|MEM_LIMIT L2|132.85|131.92|133.11|131.50|58 / 21 / 13.2|
|128|MEM_LIMIT L1|226.69|225.71|224.11|223.20|58 / 21 / 13.2|

R32 matched all five. R64 Direct confirmed only L1. R128 no Direct lock. Four related generation methods agree across all panels. Resource cuts W005 S3 and W023 I3 each saved one oracle per panel. No extra joint cut. No general speed claim from one network. Preserve original runs. Priorities are matched memory controls for Direct and profiling non-solver time before larger tests.
