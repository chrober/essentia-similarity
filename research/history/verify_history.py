#!/usr/bin/env python3
"""Verify original historical aggregate bytes and mirrored Git blobs offline."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    "data/hybrid-retrieval.json": "727fca1929d0257aa0a0fdd87b17b225d548bd31bb89e87b2b7d3f3a5cd1790f",
    "data/human-pilot-replay.json": "a339e2dfc4bb79c189505e1401a306778a0d1f762a73e0091af04f7ba382e45e",
    "engineering-data/pi-phase-timing.json": "a4651feac2270a5f8ac9ebd9bffaa0d8fb038462a84a616373caaf9fd86221f7",
    "engineering-data/pi-io-profile-20261215-172640-8caaa120.json": "1b0ae253587299f5a8e88752ea0b5c433031ac7b133f4f911f8da01abba78a8e",
    "engineering-data/projection-report.json": "a9a09500fa962bd04cde1dd2417a6598e3b9388c15b3eee09687763075074e9d",
    "engineering-data/projection-ab-report.json": "6f8dd0e8f95e5b950fb650d4350ecee2fad41ad8f85b517067f62f53cc123ef3",
    "engineering-data/guidance-real-sidecar-smoke.json": "04604b58c5dc87bc723a4eac8dd80f30818a80135b4d9668fb69d0b9a20dd83f",
    "engineering-data/guidance-real-sidecar-smoke-pi.json": "7861f5a181d26de6cf2e349bddef2f5c311e017efc7df5877934a9ac4ad9cdc2",
}
reports = {}
for group in ("data", "engineering-data"):
    declared = {}
    for line in (ROOT / group / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        assert "/" not in name and "\\" not in name and name not in declared
        declared[name] = digest
    assert {group + "/" + name: digest for name,digest in declared.items()} == {
        name: digest for name,digest in EXPECTED.items() if name.startswith(group + "/")
    }
    assert set(declared) == {p.name for p in (ROOT / group).glob("*.json")}
for name, digest in EXPECTED.items():
    raw = (ROOT / name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest, name
    reports[name] = json.loads(raw.decode("utf-8-sig"))
h = reports["data/hybrid-retrieval.json"]
assert h["universe"]["keys"] == 237 and h["seed_selection"]["queries"] == 10
assert len(h["comparisons"]) == 21 and len(h["candidate_pool_recall"]) == 24
assert len(h["hybrid_candidate_budgets"]["budgets"]) == 4
assert not h["production_metric_selected"] and not h["audio_byte_identity_verified"]
p = reports["data/human-pilot-replay.json"]
assert p["original_rated_pairs"] == 12 and p["music_only_pairs"] == 11
assert len(p["music_11"]["matched_all_methods"]) == 10
assert not p["fit_performed"] and not p["production_metric_selected"]
ab = reports["engineering-data/projection-ab-report.json"]
proj = reports["engineering-data/projection-report.json"]
assert ab["projection_sha256"] == proj["projection_sha256"]
assert ab["source_sha256"] == proj["source_sha256"]
assert ab["native_signal_confidence_bitwise_equal"] is True
assert ab["host_deadlines_exercised"] is False
assert proj["production_generation"] is False

inventory = json.loads((ROOT / "source-inventory.json").read_bytes())
assert inventory["schema"] == "lyrion-similarity-historical-source-inventory-v1"
paths = {(s["repository"], s["revision"], s["path"]) for s in inventory["sources"]}
assert len(paths) == len(inventory["sources"]) == 269
assert all(re.fullmatch(r"[a-f0-9]{40}", rev) for _,rev,_ in paths)
assert sum(repo == "chrober/bliss-mood-poc" for repo,_,_ in paths) == 240
assert len(inventory["historical_workflow_artifact_checks"]) == 11
assert all(x["listed_artifacts"] == 0 for x in inventory["historical_workflow_artifact_checks"])
manifest = json.loads((ROOT / "originals/manifest.json").read_bytes())
mirrors = [s for s in manifest["sources"] if s["status"] == "mirrored"]
assert len(mirrors) == 15
assert all((s["repository"],s["revision"],s["path"]) in paths for s in manifest["sources"])
for s in mirrors:
    file = ROOT / s["copy"]
    assert file.resolve().is_relative_to((ROOT / "originals").resolve())
    raw = file.read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    assert blob == s["git_blob_sha"], s["copy"]
for name in ("README.md","EVIDENCE.md","SOURCES.md","GAPS.md"):
    assert (ROOT / name).is_file()
print("Verified 8 exact historical aggregate reports, 15 original Git blobs, and 269 revision-bound source inventory entries.")
