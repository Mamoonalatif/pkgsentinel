"""Real consecutive releases give the false-alarm rate; synthetic injections into them give recall."""
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from . import registry
from .archive import read_archive
from .inject import ADAPTIVE, FAMILIES, inject
from .package import build_graph
from .score import rule_score, vector

PACKAGES = {
    "npm": ["chalk", "debug", "ms", "commander", "semver", "axios", "minimist", "uuid", "dotenv",
            "node-fetch", "chokidar", "glob", "rimraf", "mkdirp", "ws", "yargs", "esbuild", "nodemon",
            "cross-env", "execa"],
    "pypi": ["requests", "click", "six", "urllib3", "idna", "certifi", "python-dotenv", "tqdm", "rich",
             "pyyaml", "flask", "attrs", "packaging", "colorama", "httpx", "jinja2", "platformdirs",
             "wheel", "filelock", "pytest"],
}
RELEASES, HISTORY = 6, 3
METHODS = ("rules, single version", "rules, differential", "classifier, single version",
           "classifier, differential")
FPR_TARGET = 0.05


def collect(cache: Path, manifest_path: Path) -> None:
    """Download the releases listed in the manifest, creating it from the registries the first time."""
    cache.mkdir(parents=True, exist_ok=True)
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text("utf-8"))
    else:
        manifest = []
        for ecosystem, names in PACKAGES.items():
            for name in names:
                try:
                    chosen = registry.releases(ecosystem, name)[-RELEASES:]
                except Exception as error:  # a missing or oversized package is skipped and reported
                    print("skip", name, error)
                    continue
                manifest.append({"ecosystem": ecosystem, "name": name, "releases": chosen})
        manifest_path.write_text(json.dumps(manifest, indent=1), "utf-8")
    for package in manifest:
        for release in package["releases"]:
            target = cache / release["digest"]
            if target.exists():
                continue
            try:
                target.write_bytes(registry.download(release))
                print("got", package["name"], release["version"], flush=True)
            except Exception as error:
                print("skip", package["name"], release["version"], error, flush=True)


def build_samples(cache: Path, manifest_path: Path) -> list[dict]:
    samples = []
    for package in json.loads(manifest_path.read_text("utf-8")):
        eco, name = package["ecosystem"], package["name"]
        files, graphs = [], []
        for release in package["releases"]:
            path = cache / release["digest"]
            if not path.exists():
                continue
            files.append(read_archive(path.read_bytes()))
            graphs.append(build_graph(files[-1]))
        if len(graphs) <= HISTORY:
            continue
        for i in range(HISTORY, len(graphs)):
            samples.append({"package": name, "label": 0, "family": None,
                            "graph": graphs[i], "history": graphs[i - HISTORY : i]})
        pick = int(hashlib.sha256(name.encode()).hexdigest(), 16)
        for k, family in enumerate(FAMILIES):
            changed = inject(files[-1], eco, family, at_install=(pick + k) % 2 == 0, seed=pick + k)
            samples.append({"package": name, "label": 1, "family": family,
                            "graph": build_graph(changed), "history": graphs[-1 - HISTORY : -1]})
        print("analyzed", name, flush=True)
    return samples


def _matrix(samples, differential: bool) -> np.ndarray:
    return np.array([vector(s["graph"], s["history"] if differential else None) for s in samples])


def _scores(method: str, train: list, test: list) -> tuple[np.ndarray, np.ndarray]:
    differential = method.endswith("differential")
    if method.startswith("rules"):
        return tuple(np.array([rule_score(s["graph"], s["history"] if differential else None) for s in part])
                     for part in (train, test))
    model = LogisticRegression(C=1.0, max_iter=5000, class_weight="balanced")
    model.fit(_matrix(train, differential), [s["label"] for s in train])
    return tuple(model.decision_function(_matrix(part, differential)) for part in (train, test))


def evaluate(samples: list[dict], seeds: int = 10) -> dict:
    """Packages are split in half; the tested attack family is never in training (leave one family out)."""
    packages = sorted({s["package"] for s in samples})
    records = {m: {"fpr": [], "recall": {f: [] for f in FAMILIES}} for m in METHODS}
    for seed in range(seeds):
        order = np.random.default_rng(seed).permutation(len(packages))
        train_names = {packages[i] for i in order[: len(packages) // 2]}
        for held in FAMILIES:
            train = [s for s in samples if s["package"] in train_names and s["family"] != held]
            test = [s for s in samples if s["package"] not in train_names and s["family"] in (None, held)]
            labels = np.array([s["label"] for s in test])
            for method in METHODS:
                train_scores, test_scores = _scores(method, train, test)
                benign = train_scores[[s["label"] == 0 for s in train]]
                threshold = np.quantile(benign, 1 - FPR_TARGET, method="higher")
                alarms = test_scores > threshold
                records[method]["fpr"].append(float(alarms[labels == 0].mean()))
                records[method]["recall"][held].append(float(alarms[labels == 1].mean()))
    out = {}
    for method, r in records.items():
        per_family = {f: float(np.mean(v)) for f, v in r["recall"].items()}
        def overall(fams, recall=r["recall"]):
            return np.mean([recall[f] for f in fams], axis=0)
        plain = overall([f for f in FAMILIES if f not in ADAPTIVE])
        evasive = overall(ADAPTIVE)
        out[method] = {"false alarm rate": [float(np.mean(r["fpr"])), float(np.std(r["fpr"]))],
                       "recall": [float(plain.mean()), float(plain.std())],
                       "recall on evasive": [float(evasive.mean()), float(evasive.std())],
                       "per family": per_family}
    return out


def markdown(result: dict, meta: dict) -> str:
    lines = [(f"{meta['packages']} packages, {meta['updates']} real updates (assumed benign), "
             f"{meta['injected']} synthetic injections; {meta['seeds']} package splits x "
             f"{len(FAMILIES)} held-out families. Threshold: {FPR_TARGET:.0%} false alarms on training "
             "packages."), "",
             ("| method | false alarms on held-out real updates | recall, plain families | "
             "recall, evasive families |"), "|---|---|---|---|"]
    for method, r in result.items():
        def cell(k, row=r):
            return f"{row[k][0]:.3f} ± {row[k][1]:.3f}"
        lines.append(f"| {method} | {cell('false alarm rate')} | {cell('recall')} | "
                     f"{cell('recall on evasive')} |")
    lines += ["", "| family (recall) | " + " | ".join(METHODS) + " |", "|---" * (len(METHODS) + 1) + "|"]
    for family in FAMILIES:
        lines.append(f"| {family} | " + " | ".join(f"{result[m]['per family'][family]:.2f}"
                                                   for m in METHODS) + " |")
    return "\n".join(lines) + "\n"


def run(cache: Path, manifest_path: Path, out: Path, seeds: int = 10) -> str:
    samples = build_samples(cache, manifest_path)
    meta = {"packages": len({s["package"] for s in samples}), "seeds": seeds,
            "updates": sum(s["label"] == 0 for s in samples), "injected": sum(s["label"] for s in samples)}
    result = evaluate(samples, seeds)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps({"meta": meta, "methods": result}, indent=1), "utf-8")
    text = markdown(result, meta)
    (out / "results.md").write_text(text, "utf-8")
    return text
