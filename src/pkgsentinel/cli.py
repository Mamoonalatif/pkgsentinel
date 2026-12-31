import argparse
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path

from . import registry
from .archive import read_archive, read_path
from .package import build_graph
from .report import analyze, explain, sarif


def load(target: str, previous: int) -> tuple[dict, list[dict]]:
    """A path, or npm:name@version / pypi:name@version (history is fetched automatically)."""
    m = re.fullmatch(r"(npm|pypi):(.+?)(?:@([\w.]+))?", target)
    if not m:
        return read_path(Path(target)), []
    ecosystem, name, version = m.groups()
    all_releases = registry.releases(ecosystem, name)
    index = len(all_releases) - 1 if version is None else next(
        (i for i, r in enumerate(all_releases) if r["version"] == version), None)
    if index is None:
        raise ValueError(f"no release {version} of {name}")
    def fetch(r):
        return read_archive(registry.download(r))
    return fetch(all_releases[index]), [fetch(r) for r in all_releases[max(0, index - previous) : index]]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pkgsentinel")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("scan", help="scan a package without installing it")
    p.add_argument("target", help="directory, archive, npm:name@version or pypi:name@version")
    p.add_argument("--history", type=Path, action="append", default=[], help="earlier release (repeatable)")
    p.add_argument("--previous", type=int, default=3, help="registry releases to compare with")
    p.add_argument("--json", action="store_true")
    p.add_argument("--sarif", type=Path)
    p.add_argument("--ollama", metavar="MODEL", help="add a local-model summary")
    p = sub.add_parser("serve", help="web page on 127.0.0.1")
    p.add_argument("--port", type=int, default=8002)
    for name, help_text in (("collect", "download the evaluation releases"), ("eval", "run the experiments")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--cache", type=Path, default=Path("data/cache"))
        p.add_argument("--manifest", type=Path, default=Path("results/manifest.json"))
    args = parser.parse_args(argv)

    if args.command == "scan":
        try:
            files, history = load(args.target, args.previous)
            history += [read_path(h) for h in args.history]
        except (OSError, ValueError, tarfile.TarError, zipfile.BadZipFile) as error:
            print(f"cannot scan {args.target}: {error}", file=sys.stderr)
            raise SystemExit(2) from None  # 1 means "suspicious", so failures need their own code
        report = analyze(build_graph(files), [build_graph(h) for h in history] if history else None)
        print(json.dumps(report, indent=2) if args.json else explain(report, args.ollama))
        if args.sarif:
            args.sarif.write_text(json.dumps(sarif(report), indent=2), "utf-8")
        raise SystemExit(1 if report["suspicious"] else 0)
    if args.command == "serve":
        import uvicorn

        from .web import create_app

        uvicorn.run(create_app(), host="127.0.0.1", port=args.port)
        return
    from . import evaluate

    if args.command == "collect":
        evaluate.collect(args.cache, args.manifest)
    else:
        print(evaluate.run(args.cache, args.manifest, Path("results")))


if __name__ == "__main__":
    main()
