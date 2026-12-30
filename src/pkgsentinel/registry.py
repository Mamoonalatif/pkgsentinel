"""Fetch release metadata and archives from the two official registries, checking their published hashes."""
import base64
import hashlib
import json
import re
import urllib.parse
import urllib.request

HOSTS = {"registry.npmjs.org", "pypi.org", "files.pythonhosted.org"}
MAX_BYTES = 30_000_000


def get(url: str, limit: int = MAX_BYTES) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS:
        raise ValueError(f"refusing to fetch {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "pkgsentinel"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{url} is larger than {limit} bytes")
    return data


def releases(ecosystem: str, name: str) -> list[dict]:
    """Final releases, oldest first: {"version", "time", "url", "algorithm", "digest"}."""
    if not re.fullmatch(r"(@[\w.-]+/)?[\w.-]+", name):
        raise ValueError("bad package name")
    out = []
    if ecosystem == "npm":
        meta = json.loads(get(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}"))
        for version, info in meta["versions"].items():
            algorithm, b64 = info["dist"]["integrity"].split("-", 1) if "integrity" in info["dist"] else (
                "sha1", None)
            digest = base64.b64decode(b64).hex() if b64 else info["dist"]["shasum"]
            out.append({"version": version, "time": meta["time"][version], "url": info["dist"]["tarball"],
                        "algorithm": algorithm, "digest": digest})
    else:
        meta = json.loads(get(f"https://pypi.org/pypi/{name}/json"))
        for version, files in meta["releases"].items():
            usable = sorted((f for f in files if not f["yanked"] and
                             (f["packagetype"] == "sdist" or f["filename"].endswith("none-any.whl"))),
                            key=lambda f: f["packagetype"] != "sdist")
            if usable:
                f = usable[0]
                out.append({"version": version, "time": f["upload_time_iso_8601"], "url": f["url"],
                            "algorithm": "sha256", "digest": f["digests"]["sha256"]})
    final = [r for r in out if re.fullmatch(r"\d+(\.\d+)*(\.post\d+)?", r["version"])]
    return sorted(final, key=lambda r: r["time"])


def download(release: dict) -> bytes:
    blob = get(release["url"])
    if hashlib.new(release["algorithm"], blob).hexdigest() != release["digest"]:
        raise ValueError(f"hash mismatch for {release['url']}")
    return blob
