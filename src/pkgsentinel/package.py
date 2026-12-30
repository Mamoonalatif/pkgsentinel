"""Whole-package graph: which edges exist, and whether they run at install time."""
import json
import re
from dataclasses import dataclass, field

from .js_analyzer import analyze_javascript
from .python_analyzer import analyze_python

HOOKS = ("preinstall", "install", "postinstall")
SKIP = re.compile(r"(^|/)(tests?|__tests__|docs?|examples?|benchmarks?)/|\.min\.js$")


@dataclass
class Graph:
    edges: dict = field(default_factory=dict)  # edge -> first file showing it
    blobs: int = 0
    hooks: tuple = ()
    unparsed: int = 0


def install_files(files: dict[str, str]) -> tuple[set[str], tuple]:
    """Files executed during installation, and the npm hook commands."""
    run = {n for n in files if n == "setup.py" or n.endswith(".pth")}
    hooks: list[str] = []
    try:
        scripts = json.loads(files.get("package.json", "{}")).get("scripts", {})
    except (ValueError, AttributeError):
        scripts = {}
    for name in HOOKS:
        command = str(scripts.get(name, ""))
        if command:
            hooks.append(command)
            run |= {n.removeprefix("./") for n in re.findall(r"[\w./-]+\.[cm]?js", command)}
    return run, tuple(hooks)


def build_graph(files: dict[str, str]) -> Graph:
    installs, hooks = install_files(files)
    graph = Graph(hooks=hooks)
    for name in sorted(files):
        if SKIP.search(name) and name not in installs:
            continue
        if name.endswith((".py", ".pth")):
            facts = analyze_python(files[name])
        elif name.endswith((".js", ".cjs", ".mjs")):
            facts = analyze_javascript(files[name])
        else:
            continue
        if facts is None:
            graph.unparsed += 1
            continue
        graph.blobs += facts.blobs
        for edge in facts.edges("install" if name in installs else "runtime"):
            graph.edges.setdefault(edge, name)
    for command in hooks:  # inline hook commands such as "curl ... | sh"
        if re.search(r"\b(curl|wget)\b", command):
            graph.edges.setdefault(("network", "exec", "install", "flow"), "package.json")
        if re.search(r"node\s+-e|sh\s+-c|\|\s*(ba)?sh\b", command):
            graph.edges.setdefault(("decoded", "eval", "install", "near"), "package.json")
    return graph
