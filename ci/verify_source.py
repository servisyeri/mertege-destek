"""Verify the published source archive and R6b overlay; never execute client code."""
import hashlib, json
from pathlib import Path, PurePosixPath
r = Path(__file__).resolve().parents[1]
m = json.loads((r / "SOURCE-FILES-SHA256.json").read_text())
for name, expected in m.items():
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or "\\" in name:
        raise ValueError("Unsafe manifest path")
    p = r / name
    if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(r):
        raise ValueError("Missing or escaped source: " + name)
    if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
        raise ValueError("Source drift: " + name)
o = json.loads((r / "branding-r6-overlay/branding-overlay.json").read_text())
assert o["productVersion"] == "1.5.5.75" and len(o["files"]) == 9
for item in o["files"]:
    p = r / "branding-r6-overlay" / item["path"]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
    baseline = m.get("source/" + item["path"])
    assert baseline == item["beforeSha256"]
assert (r / "LICENSE").read_bytes() == (r / "source/LICENCE").read_bytes()
print(json.dumps({"sourceFiles": len(m), "overlayFiles": len(o["files"]), "hashes": "PASS", "windowsBuild": False, "signed": False}))
