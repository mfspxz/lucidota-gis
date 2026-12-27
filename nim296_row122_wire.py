#!/usr/bin/env python3
"""nim296 row 122 wire/trace/production-E2E (night lane S).

Row 122 = PALANTOUR crates restored live (gis/restored/
gis-relevant: 8 of 64 crates as extracted source, no manifests).
Wire consumer: (1) custody inventory — per-crate .rs counts and
a sha256 manifest over all 128 files, recomputed twice equal
(trace equivalence), tampered copy moves the manifest;
(2) pt-receipts (the one complete, self-contained restored
crate) compiled and run in a temp crate with a reconstructed
manifest (serde/chrono from the offline cargo cache): its unit
tests pass and a consumer binary serializes/parses a
CompletionReport, rejects malformed JSON, and shows
strongest_evidence=None for a validation-free Done claim.
Residuals kept, not laundered: 7 of 8 restored crates are
partial source (inventory/parse custody only, not built),
56 of 64 crates remain pack-only, manifest reconstructed.
No NIM. Run: python3 nim296_row122_wire.py
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESTORED = ROOT / "restored/gis-relevant"
EXPECTED = {"pt-bridge-matrix": 4, "pt-bridge-odin": 6, "pt-cli": 3,
            "pt-mcp": 10, "pt-odin-viewer": 1, "pt-oracle": 14,
            "pt-receipts": 2, "pt-scrapers": 88}
ENV = {**os.environ,
       "PATH": str(Path.home() / ".cargo/bin") + ":" + os.environ["PATH"]}
CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append(name)
    print(("PASS" if cond else "FAIL"), name, detail)
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def manifest(base):
    entries = {}
    for path in sorted(base.rglob("*.rs")):
        rel = str(path.relative_to(base))
        entries[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    digest = hashlib.sha256(json.dumps(
        entries, sort_keys=True).encode()).hexdigest()
    return entries, digest


def main():
    counts = {d.name: len(list(d.rglob("*.rs")))
              for d in sorted(RESTORED.iterdir()) if d.is_dir()}
    check("122 eight restored crates with pinned counts",
          counts == EXPECTED, str(counts))
    entries1, digest1 = manifest(RESTORED)
    entries2, digest2 = manifest(RESTORED)
    check("122 manifest trace equal, 128 files",
          digest1 == digest2 and len(entries1) == 128,
          f"{len(entries1)} files {digest1[:12]}")
    tmp = Path(tempfile.mkdtemp(prefix="row122-wire-"))
    copy = tmp / "gis-relevant"
    shutil.copytree(RESTORED, copy)
    victim = copy / "pt-receipts/src/lib.rs"
    victim.write_text(victim.read_text() + "\n// lane-s tamper\n")
    _, digest3 = manifest(copy)
    check("122 tampered source moves manifest", digest3 != digest1)

    # pt-receipts temp crate: reconstructed manifest, offline deps.
    crate = tmp / "pt-receipts"
    (crate / "src").mkdir(parents=True)
    shutil.copy(RESTORED / "pt-receipts/src/lib.rs",
                crate / "src/lib.rs")
    (crate / "Cargo.toml").write_text(
        '[package]\nname = "pt-receipts"\nversion = "0.1.0"\n'
        'edition = "2021"\n\n[dependencies]\n'
        'serde = { version = "1", features = ["derive"] }\n'
        'serde_json = "1"\n'
        'chrono = { version = "0.4", features = ["serde"] }\n')
    (crate / "src/main.rs").write_text(
        "use pt_receipts::{CompletionReport, CompletionStatus,\n"
        "    ValidationReceipt, ValidationResult, EvidenceLevel};\n"
        "fn main() {\n"
        "    let report = CompletionReport {\n"
        "        status: CompletionStatus::Done,\n"
        "        summary: \"lane-s consumer\".into(),\n"
        "        changed_artifacts: vec![],\n"
        "        validations: vec![ValidationReceipt {\n"
        "            command: \"cargo test\".into(),\n"
        "            exit_code: Some(0),\n"
        "            started_at: chrono::Utc::now(),\n"
        "            finished_at: chrono::Utc::now(),\n"
        "            result: ValidationResult::Pass,\n"
        "            output_digest: \"ok\".into(), }],\n"
        "        unresolved_findings: vec![], blockers: vec![],\n"
        "        assumptions: vec![], follow_up_tasks: vec![], };\n"
        "    let json = serde_json::to_string(&report).unwrap();\n"
        "    let back: CompletionReport =\n"
        "        serde_json::from_str(&json).unwrap();\n"
        "    assert_eq!(back.status, CompletionStatus::Done);\n"
        "    assert!(back.all_validations_passed());\n"
        "    assert_eq!(back.strongest_evidence(),\n"
        "        Some(EvidenceLevel::Tested));\n"
        "    let empty: CompletionReport = serde_json::from_str(\n"
        "        r#\"{\"status\":\"done\",\"summary\":\"claimed\"}\"#)\n"
        "        .unwrap();\n"
        "    assert_eq!(empty.strongest_evidence(), None);\n"
        "    assert!(serde_json::from_str::<CompletionReport>(\n"
        "        \"{not json\").is_err());\n"
        "    println!(\"pt-receipts consumer ok {}\", json.len());\n"
        "}\n")
    p = subprocess.run(["cargo", "test", "--offline", "-j1"],
                       cwd=crate, env=ENV, capture_output=True,
                       text=True, timeout=600)
    check("122 pt-receipts unit tests pass",
          p.returncode == 0 and "4 passed" in p.stdout + p.stderr,
          (p.stdout + p.stderr)[-400:])
    p = subprocess.run(["cargo", "run", "--offline", "-j1", "-q"],
                       cwd=crate, env=ENV, capture_output=True,
                       text=True, timeout=600)
    check("122 pt-receipts consumer E2E",
          p.returncode == 0
          and "pt-receipts consumer ok" in p.stdout,
          p.stdout[-200:] + p.stderr[-200:])
    shutil.rmtree(tmp)
    print(f"PASS {len(CHECKS)}/{len(CHECKS)} checks (row 122)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
