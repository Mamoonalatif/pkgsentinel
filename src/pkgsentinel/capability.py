"""Vocabulary of the capability graph shared by the Python and JavaScript analyzers.

An edge is (source, sink, phase, strength): data of kind `source` reaches a `sink`, in code that runs at
"install" or "runtime", either by tracked dataflow ("flow") or only because both sit in one file ("near").
"""
import re

SOURCES = ("env", "secret_file", "host_info", "network", "decoded")
SINKS = ("network", "exec", "eval", "write")
SECRET_PATH = re.compile(r"\.ssh|id_rsa|id_ed25519|\.npmrc|\.pypirc|\.aws[/\\]|\.netrc|/etc/passwd|"
                         r"\.git-credentials|\.docker[/\\]config|wallet\.dat|Login Data", re.IGNORECASE)
BLOB = re.compile(r"^[A-Za-z0-9+/=]{200,}$|^(?:\\x[0-9a-fA-F]{2}){40,}$|^[0-9a-fA-F]{200,}$")


def literal_kinds(text: str) -> set[str]:
    return {"secret_file"} if SECRET_PATH.search(text) else set()


class Facts:
    """What one file does."""

    def __init__(self):
        self.sources: set[str] = set()
        self.sinks: set[str] = set()
        self.flows: set[tuple[str, str]] = set()
        self.blobs = 0

    def sink(self, kind: str, argument_kinds: set[str]) -> None:
        self.sinks.add(kind)
        self.flows |= {(s, kind) for s in argument_kinds if (s, kind) != ("network", "network")}

    def edges(self, phase: str) -> set[tuple]:
        near = {(s, k, phase, "near") for s in self.sources for k in self.sinks
                if (s, k) != ("network", "network") and (s, k) not in self.flows}
        return {(s, k, phase, "flow") for s, k in self.flows} | near
