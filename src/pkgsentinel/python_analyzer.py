"""Python: ast walk with flow-insensitive taint through variable names inside one file."""
import ast

from .capability import BLOB, Facts, literal_kinds

SOURCE_CALLS = {
    "os.getenv": "env", "os.environ.get": "env", "os.environ.items": "env", "os.environ.copy": "env",
    "platform.node": "host_info", "platform.uname": "host_info", "socket.gethostname": "host_info",
    "getpass.getuser": "host_info", "os.getlogin": "host_info", "os.uname": "host_info",
    "urllib.request.urlopen": "network", "urllib.request.urlretrieve": "network", "requests.get": "network",
    "socket.socket": "network", "socket.create_connection": "network",
    "base64.b64decode": "decoded", "base64.b32decode": "decoded", "base64.b85decode": "decoded",
    "bytes.fromhex": "decoded", "codecs.decode": "decoded", "zlib.decompress": "decoded",
    "marshal.loads": "decoded",
}
SINK_CALLS = {
    "urllib.request.urlopen": "network", "urllib.request.Request": "network", "requests.post": "network",
    "requests.put": "network", "requests.get": "network", "socket.socket": "network",
    "socket.getaddrinfo": "network", "socket.gethostbyname": "network", "socket.create_connection": "network",
    "http.client.HTTPSConnection": "network", "http.client.HTTPConnection": "network",
    "os.system": "exec", "os.popen": "exec", "os.execv": "exec", "os.execve": "exec", "os.spawnl": "exec",
    "subprocess.run": "exec", "subprocess.Popen": "exec", "subprocess.call": "exec",
    "subprocess.check_output": "exec", "subprocess.check_call": "exec", "pty.spawn": "exec",
    "eval": "eval", "exec": "eval",
}
# methods that send data over an already-open connection
METHOD_SINKS = {"connect": "network", "sendall": "network", "sendto": "network"}


class _File:
    def __init__(self, tree: ast.AST):
        self.facts, self.names, self.vars = Facts(), {}, {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    root = a.name.split(".")[0]
                    self.names[a.asname or root] = a.name if a.asname else root
            elif isinstance(node, ast.ImportFrom) and node.module:
                for a in node.names:
                    self.names[a.asname or a.name] = f"{node.module}.{a.name}"

    def dotted(self, node) -> str:
        if isinstance(node, ast.Name):
            return self.names.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return f"{self.dotted(node.value)}.{node.attr}"
        if isinstance(node, ast.Call) and self.dotted(node.func) in ("__import__", "importlib.import_module"):
            if node.args and isinstance(node.args[0], ast.Constant):
                return str(node.args[0].value)
        return "?"

    def kinds(self, node) -> set[str]:
        """Source kinds present anywhere inside an expression."""
        out: set[str] = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Name):
                out |= self.vars.get(n.id, set())
            elif isinstance(n, ast.Constant) and isinstance(n.value, str):
                out |= literal_kinds(n.value)
            if isinstance(n, ast.Call) and self.dotted(n.func) in SOURCE_CALLS:
                out.add(SOURCE_CALLS[self.dotted(n.func)])
            if isinstance(n, ast.Attribute) and self.dotted(n) == "os.environ":
                out.add("env")
        return out

    def assign(self, targets, value) -> None:
        kinds = self.kinds(value)
        for target in targets:
            for n in ast.walk(target):
                if isinstance(n, ast.Name) and kinds:
                    self.vars.setdefault(n.id, set()).update(kinds)


def analyze_python(text: str) -> Facts | None:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return None
    f = _File(tree)
    for _ in range(2):  # second pass picks up values assigned before use in source order
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                f.assign(node.targets, node.value)
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)) and node.value:
                f.assign([node.target], node.value)
            elif isinstance(node, ast.withitem) and node.optional_vars:
                f.assign([node.optional_vars], node.context_expr)
            elif isinstance(node, ast.For):
                f.assign([node.target], node.iter)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            f.facts.sources |= literal_kinds(node.value)
            f.facts.blobs += bool(BLOB.match(node.value))
        elif isinstance(node, ast.Attribute) and f.dotted(node) == "os.environ":
            f.facts.sources.add("env")
        if not isinstance(node, ast.Call):
            continue
        name = f.dotted(node.func)
        arguments = [*node.args, *[k.value for k in node.keywords]]
        passed = set().union(*[f.kinds(a) for a in arguments]) if arguments else set()
        if name in SOURCE_CALLS:
            f.facts.sources.add(SOURCE_CALLS[name])
        sink = SINK_CALLS.get(name) or METHOD_SINKS.get(name.rsplit(".", 1)[-1])
        if name == "open" and len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
            sink = "write" if set(str(node.args[1].value)) & set("wa") else None
        if sink:
            f.facts.sink(sink, passed)
    return f.facts
