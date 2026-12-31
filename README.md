# PkgSentinel

![PkgSentinel, with its mascot Jasoos](docs/banner.svg)

[![CI](https://github.com/Mamoonalatif/pkgsentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/Mamoonalatif/pkgsentinel/actions/workflows/ci.yml)

Flags an npm or PyPI release that **gains** dangerous behaviour compared with the package's own history,
without installing or running it.

## Screenshots

![Scan result for the demo package](docs/result.png)

`pkgsentinel serve` after **Run demo**: a made-up library whose new version adds an install script that sends
environment variables away.

## Problem

A hijacked package looks almost like the previous release. Scanning one version raises alarms on every
library that legitimately reads environment variables or opens sockets.

## Architecture

```mermaid
flowchart LR
  R[Registry or file] --> A[Read archive in memory]
  H[Previous releases] --> A
  A --> P[Python ast] --> G[Capability graph]
  A --> J[tree-sitter JavaScript] --> G
  G --> D[New edges vs history] --> S[Rules score] --> V[Verdict, JSON, SARIF]
  V --> E[Template or local-model explanation]
```

## Method

- A graph edge is *source → sink* (environment, credential file, machine details, network data or decoded
  data → network, shell, eval or file write), tagged install-time or runtime, and dataflow or same-file.
- **Differential score**: only edges no earlier release had. The verdict is the sum of the three heaviest
  new edges (plus new install hooks and encoded blobs) against a fixed threshold.
- **Safety**: nothing is extracted to disk or executed; archive size and paths are limited; downloads are
  restricted to the two registries and hash-checked.
- **Prompt injection**: the optional local model sees only the edge list with sanitised file names, never
  source text, and cannot change the verdict.

## Run it

```powershell
pip install -e ".[web,dev]"
pytest
pkgsentinel serve                 # web page on http://127.0.0.1:8002
pkgsentinel scan npm:chalk
pkgsentinel scan path\to\package.tgz --history path\to\previous.tgz --sarif out.sarif
pkgsentinel collect
pkgsentinel eval
```

`scan` exits with code 1 when the release is suspicious. `action.yml` wraps it as a GitHub Action.

## Results

`pkgsentinel collect` fetches the exact releases in [results/manifest.json](results/manifest.json);
`pkgsentinel eval` writes [results/results.md](results/results.md). 40 popular packages (20 npm, 20 PyPI),
120 real release-to-release updates assumed benign, 320 synthetic injections, 10 package splits, each time
testing an attack family that was not in training.

| method | false alarms on held-out real updates | recall, 6 plain families | recall, 2 evasive families |
|---|---|---|---|
| rules, single version | 0.043 | 0.28 | 0.05 |
| **rules, differential** | **0.010** | **0.99** | 0.32 |
| classifier, single version | 0.059 | 0.66 | 0.34 |
| classifier, differential | 0.009 | 0.67 | 0.30 |

- Comparing with history helps: the rules go from 0.28 to 0.99 recall with fewer false alarms.
- **The trained classifier does worse than the hand-written rules** on families it has not seen.
- **Evasive payloads mostly get through** (module names built from strings, or data passed between files).

**Read the 0.99 with caution.** The payloads are synthetic, and the same author wrote them and the rules,
so they exercise exactly what the analyzer looks for. This is not an estimate of recall on real malware.
The false-alarm rate comes from real updates, but only of 40 well-maintained popular packages.

## Limitations

- No evaluation on real malware, and no comparison with GuardDog (the planned external baseline).
- Analysis is per file: no flow across files or through dynamic names. Flow ignores statement order.
- Function bodies are skipped when tracking values, and very large expressions are cut off.
- A package with no history gets the single-version view, which is much weaker.
- The threshold favours few false alarms. An update that only adds run-time code sending every environment
  variable to the network scores 2.25 against a threshold of 6: it is listed, but the package is not flagged.
- A patient attacker can add the behaviour over several releases.
- The `--ollama` summary has not been run with a real model here.

To evaluate on public malware datasets such as
[DataDog's](https://github.com/DataDog/malicious-software-packages-dataset), use a disposable isolated
runner. **Never download samples to a personal machine.**

## Prior work

Comparing releases is not new, and PkgSentinel is a small variant of it.

- F. Froh, M. Gobbi, J. Kinder, *Differential Static Analysis for Detecting Malicious Updates to Open Source
  Packages*, SCORED 2023
  ([PDF](https://www.plai.ifi.lmu.de/publications/scored23-diff-codeql.pdf)): CodeQL-based, npm.
- *RogueOne* (Sofaer et al., 2024, [project page](https://www.cs.columbia.edu/~junfeng/papers/rogueone/)):
  differential data-flow analysis of package updates and their use of external APIs.
- [GuardDog](https://github.com/DataDog/guarddog): rule-based scanning of a single version.

Neither paper's system is reproduced or compared against here.

## Licence

MIT.
