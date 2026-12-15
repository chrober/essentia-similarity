#!/usr/bin/env python3
"""Independent stdlib checks; no network, no library data, no plotting stack."""
import hashlib
import json
from pathlib import Path
import tempfile
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    "association.json": (102618, "1d1dc3463ebbf0d83f44cd7bbd46afb5deb51f8ae6356384acb27c7fe25073b8"),
    "covariance-cca.json": (2212082, "086bfef3ed40b740f2e2f431f558a4b9a6e13afb1ac4ecd20ce95ab551b4857f"),
}
for name, (size, digest) in EXPECTED.items():
    raw = (ROOT / "data" / name).read_bytes()
    assert len(raw) == size and hashlib.sha256(raw).hexdigest() == digest, name
a = json.loads((ROOT / "data/association.json").read_bytes())
c = json.loads((ROOT / "data/covariance-cca.json").read_bytes())
assert a["matched_track_count"] == c["matched_track_count"] == 65028
assert c["reference_report_sha256"] == EXPECTED["association.json"][1]
assert a["snapshot_digests"] == c["snapshot_digests"]
assert not c["cca_holdout_evaluated"] and not c["cca_weights_exported"]
assert not c["production_metric_selected"] and not c["human_labels_used"]
summary = json.loads((ROOT / "figures/summary.json").read_bytes())
assert abs(sum(summary["cross_svd_squared_share_percent"]) - 100) < 1e-6
assert abs(summary["cross_svd_squared_share_percent"][0] - 90.01905) < 1e-5
assert abs(sum(r["percent"] for r in summary["expected_distance_contributions"]) - 100) < 1e-6
files = sorted((ROOT / "figures").glob("*.svg"))
assert len(files) == 38
ns = "{http://www.w3.org/2000/svg}"
allowed = {ns + name for name in ("svg","title","desc","style","rect","text","line","path","circle")}
gallery = (ROOT / "README.md").read_text(encoding="utf-8")
for file in files:
    assert f"](figures/{file.name})" in gallery, file.name
    svg = ET.parse(file).getroot()
    assert svg.tag == ns + "svg"
    assert svg.find(ns + "title") is not None and svg.find(ns + "desc") is not None
    assert int(svg.attrib["width"]) > 0 and int(svg.attrib["height"]) > 0
    for element in svg.iter():
        assert element.tag in allowed, (file.name,element.tag)
        assert not any(key.startswith("on") or key.endswith("href") for key in element.attrib)
# Negative checks in a temporary private copy, never modify repository inputs.
with tempfile.TemporaryDirectory() as d:
    dest = Path(d) / "archive"
    shutil.copytree(ROOT, dest)
    script = dest / "generate_figures.mjs"
    data = dest / "data/association.json"
    original = data.read_bytes()
    data.write_bytes(original + b"\n")
    proc = subprocess.run(["node", str(script), "--check"], capture_output=True, timeout=30)
    assert proc.returncode != 0 and b"archived source checksum mismatch" in proc.stderr
    data.write_bytes(original)
    target = dest / "figures/feature-ranking.svg"
    target.write_bytes(target.read_bytes() + b"\n")
    proc = subprocess.run(["node", str(script), "--check"], capture_output=True, timeout=30)
    assert proc.returncode != 0 and b"figure drift: feature-ranking.svg" in proc.stderr
print(f"Verified both original report hashes, {len(files)} safe SVG structures, gallery links, and checksum/drift refusal.")
