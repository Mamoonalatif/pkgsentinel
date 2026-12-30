40 packages, 120 real updates (assumed benign), 320 synthetic injections; 10 package splits x 8 held-out families. Threshold: 5% false alarms on training packages.

| method | false alarms on held-out real updates | recall, plain families | recall, evasive families |
|---|---|---|---|
| rules, single version | 0.043 ± 0.071 | 0.283 ± 0.203 | 0.048 ± 0.078 |
| rules, differential | 0.010 ± 0.008 | 0.988 ± 0.012 | 0.320 ± 0.042 |
| classifier, single version | 0.059 ± 0.040 | 0.663 ± 0.026 | 0.338 ± 0.039 |
| classifier, differential | 0.009 ± 0.008 | 0.665 ± 0.024 | 0.295 ± 0.044 |

| family (recall) | rules, single version | rules, differential | classifier, single version | classifier, differential |
|---|---|---|---|---|
| env_exfil | 0.24 | 0.98 | 0.31 | 0.30 |
| credential_theft | 0.64 | 0.98 | 0.51 | 0.49 |
| download_exec | 0.09 | 1.00 | 1.00 | 1.00 |
| encoded_exec | 0.48 | 0.98 | 0.26 | 0.22 |
| reverse_shell | 0.09 | 1.00 | 1.00 | 1.00 |
| host_beacon | 0.17 | 0.98 | 0.90 | 0.98 |
| hidden_import | 0.05 | 0.27 | 0.32 | 0.27 |
| split_files | 0.04 | 0.36 | 0.36 | 0.32 |
