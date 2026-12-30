"""JavaScript: tree-sitter walk with the same flow-insensitive taint as the Python analyzer."""
import tree_sitter_javascript
from tree_sitter import Language, Parser

from .capability import BLOB, Facts, literal_kinds

LANGUAGE = Language(tree_sitter_javascript.language())
MODULES = {"child_process": "cp", "http": "http", "https": "http", "net": "net", "dns": "dns", "os": "os",
           "fs": "fs", "fs/promises": "fs", "axios": "http", "node-fetch": "http", "request": "http"}
HOST_INFO = {"os.hostname", "os.userInfo", "os.networkInterfaces", "os.homedir"}
NETWORK_CALLS = {"fetch", "http.request", "http.get", "http.post", "net.connect", "net.createConnection",
                 "dns.lookup", "dns.resolve", "dns.resolveTxt", "XMLHttpRequest", "WebSocket"}
EXEC = {"cp.exec", "cp.execSync", "cp.spawn", "cp.spawnSync", "cp.execFile", "cp.execFileSync", "cp.fork"}
WRITE = {"fs.writeFile", "fs.writeFileSync", "fs.appendFile", "fs.appendFileSync", "fs.createWriteStream"}
DECODE = {"atob", "String.fromCharCode", "zlib.inflateSync", "zlib.gunzipSync"}


FUNCTIONS = {"function_expression", "arrow_function", "function_declaration", "method_definition", "class",
             "class_declaration", "generator_function"}
MAX_NODES = 2000  # per expression; keeps minified bundles from costing quadratic time


def expression_nodes(node):
    """Nodes of an expression, not descending into function bodies (they are not data values)."""
    stack, seen = [node], 0
    while stack and seen < MAX_NODES:
        n = stack.pop()
        if n.type in FUNCTIONS:
            continue
        seen += 1
        yield n
        stack.extend(n.children)


def walk(node):
    stack = [node]
    while stack:  # iterative: minified files nest too deeply for recursion
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def text(node) -> str:
    return node.text.decode("utf-8", errors="replace")


class _File:
    def __init__(self):
        self.facts, self.names, self.vars = Facts(), {}, {}

    def required(self, node) -> str | None:
        """'child_process' for require("child_process") or import()."""
        if node.type != "call_expression":
            return None
        fn, args = node.child_by_field_name("function"), node.child_by_field_name("arguments")
        if fn is None or args is None or text(fn) not in ("require", "import") or not args.named_children:
            return None
        arg = args.named_children[0]
        return text(arg)[1:-1].removeprefix("node:") if arg.type == "string" else None

    def dotted(self, node) -> str:
        if node is None:
            return "?"
        if node.type == "identifier":
            return self.names.get(text(node), text(node))
        if node.type == "member_expression":
            return f"{self.dotted(node.child_by_field_name('object'))}." \
                   f"{text(node.child_by_field_name('property'))}"
        if node.type == "call_expression" and (module := self.required(node)):
            return MODULES.get(module, module)
        return "?"

    def call_kind(self, node) -> tuple[str | None, str | None]:
        """(source kind, sink kind) of a call."""
        fn = node.child_by_field_name("function") or node.child_by_field_name("constructor")
        name = self.dotted(fn)
        args = node.child_by_field_name("arguments")
        if name in HOST_INFO:
            return "host_info", None
        if name == "Buffer.from" and args is not None and "base64" in text(args) + "" or (
                name == "Buffer.from" and args is not None and "hex" in text(args)):
            return "decoded", None
        if name in DECODE:
            return "decoded", None
        if name in NETWORK_CALLS:
            return "network", "network"
        if name in EXEC:
            return None, "exec"
        if name in ("eval", "Function", "vm.runInThisContext", "vm.runInNewContext"):
            return None, "eval"
        if name in WRITE:
            return None, "write"
        return None, None

    def kinds(self, node) -> set[str]:
        out: set[str] = set()
        for n in expression_nodes(node):
            if n.type == "identifier":
                out |= self.vars.get(text(n), set())
            elif n.type in ("string", "template_string"):
                out |= literal_kinds(text(n))
            elif n.type == "member_expression" and self.dotted(n) == "process.env":
                out.add("env")
            elif n.type == "call_expression":
                source = self.call_kind(n)[0]
                if source:
                    out.add(source)
        return out

    def assign(self, target, value) -> None:
        if target is None or value is None:
            return
        module = self.required(value)
        if module:
            short = MODULES.get(module, module)
            if target.type == "identifier":
                self.names[text(target)] = short
            else:  # const {exec} = require("child_process")
                for n in walk(target):
                    if n.type in ("shorthand_property_identifier_pattern", "identifier"):
                        self.names[text(n)] = f"{short}.{text(n)}"
            return
        if value.type in ("function_expression", "arrow_function", "class", "object"):
            return  # a whole function body is not a value carrying data
        kinds = self.kinds(value)
        if kinds:
            for n in walk(target):
                if n.type in ("identifier", "shorthand_property_identifier_pattern"):
                    self.vars.setdefault(text(n), set()).update(kinds)


def analyze_javascript(source: str) -> Facts | None:
    tree = Parser(LANGUAGE).parse(source.encode("utf-8", errors="replace"))
    f = _File()
    nodes = list(walk(tree.root_node))
    assignments = [n for n in nodes if n.type in ("variable_declarator", "assignment_expression")]
    for _ in range(2):
        for n in assignments:
            f.assign(n.child_by_field_name("name") or n.child_by_field_name("left"),
                     n.child_by_field_name("value") or n.child_by_field_name("right"))
    for n in nodes:
        if n.type == "string":
            value = text(n)[1:-1]
            f.facts.sources |= literal_kinds(value)
            f.facts.blobs += bool(BLOB.match(value))
        elif n.type == "member_expression" and f.dotted(n) == "process.env":
            f.facts.sources.add("env")
        elif n.type in ("call_expression", "new_expression"):
            source, sink = f.call_kind(n)
            if source:
                f.facts.sources.add(source)
            args = n.child_by_field_name("arguments")
            if sink:
                f.facts.sink(sink, f.kinds(args) if args is not None else set())
            fn = n.child_by_field_name("function")
            # req.write(data) / socket.write(data) on an open connection
            if fn is not None and fn.type == "member_expression" and args is not None:
                if text(fn.child_by_field_name("property")) in ("write", "end", "send") and \
                        "network" in f.facts.sinks:
                    f.facts.sink("network", f.kinds(args) - {"network"})
    return f.facts
