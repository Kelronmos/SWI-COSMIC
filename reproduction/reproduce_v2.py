#!/usr/bin/env python3
"""SWI-COSMIC isolated, evidence-preserving reproduction runner."""

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

VERSIONS = [
    ("v0.1", "swi_cosmic_v01.py", "simulation_v01.json"),
    ("v0.2", "swi_cosmic_v02.py", "simulation_v02.json"),
    ("v0.3", "swi_cosmic_v03.py", "simulation_v03.json"),
    ("v0.4", "swi_cosmic_v04.py", "simulation_v04.json"),
    ("v0.5.1", "swi_cosmic_v051.py", "simulation_v051.json"),
]

VOLATILE_KEYS = {
    "timestamp_utc",
    "sha256",
    "previous_evidence_sha256",
    "previous_evidence",
}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_bytes(path.read_bytes())


def verify_embedded_hash(report):
    value = dict(report)
    supplied = value.pop("sha256", None)
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"))
    calculated = sha256_bytes(canonical.encode("utf-8"))
    return bool(supplied) and supplied == calculated, supplied, calculated


def stable_view(value):
    if isinstance(value, dict):
        return {
            key: stable_view(item)
            for key, item in value.items()
            if key not in VOLATILE_KEYS
        }
    if isinstance(value, list):
        return [stable_view(item) for item in value]
    return value


def git_value(*args):
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Git inspection failed")
    return result.stdout.strip()


def main():
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_root = ROOT.parent / (ROOT.name + "-REPRODUCTION")
    output_root.mkdir(exist_ok=True)

    run_dir = output_root / run_id
    suffix = 1
    while run_dir.exists():
        run_dir = output_root / f"{run_id}-{suffix:02d}"
        suffix += 1
    run_dir.mkdir()

    candidate = run_dir / "candidate"
    candidate.mkdir()
    candidate_evidence = candidate / "evidence"
    candidate_evidence.mkdir()

    receipt_path = run_dir / "run_receipt.json"

    receipt = {
        "schema": "swi-cosmic-independent-reproduction/v1",
        "run_id": run_dir.name,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "repository": "Kelronmos/SWI-COSMIC",
        "base_commit": None,
        "branch": None,
        "candidate_location": str(candidate),
        "execution_scope": "Copied source files executed sequentially in a separate candidate directory.",
        "source_execution": "PERFORMED_IF_RUN_REACHES_VERSION_EXECUTION",
        "hardware_execution": "NOT_PERFORMED",
        "physical_signal_execution": "NOT_PERFORMED",
        "production_authorized": "NO",
        "checks": [],
        "versions": [],
        "limitations": [
            "This is filesystem isolation, not an OS security sandbox.",
            "Copied Python source executes with the current user's permissions.",
            "No hardware or physical signals are used.",
            "A matching simulation is not independent scientific validation.",
            "Original repository source and evidence are not modified.",
        ],
    }

    def record(name, passed, detail=None):
        receipt["checks"].append({
            "check": name,
            "result": "PASS" if passed else "FAIL",
            "detail": detail,
        })
        print(("PASS" if passed else "FAIL") + ": " + name)
        if detail is not None:
            print("  " + str(detail))

    failed = False

    try:
        receipt["base_commit"] = git_value("rev-parse", "HEAD")
        receipt["branch"] = git_value("branch", "--show-current")

        input_paths = []
        for _, source_name, evidence_name in VERSIONS:
            input_paths.extend([
                source_name,
                str(Path("evidence") / evidence_name),
            ])

        unchanged = subprocess.run(
            ["git", "diff", "--quiet", "HEAD", "--", *input_paths],
            cwd=ROOT,
        ).returncode == 0

        record(
            "published_source_and_baseline_evidence_unchanged",
            unchanged,
            "Tracked source/evidence inputs compared with HEAD",
        )
        if not unchanged:
            raise RuntimeError(
                "Source or baseline evidence has tracked changes. Stop."
            )

        baseline = {}
        source_hashes = {}

        for version, source_name, evidence_name in VERSIONS:
            source = ROOT / source_name
            evidence = ROOT / "evidence" / evidence_name

            if not source.is_file() or not evidence.is_file():
                raise FileNotFoundError(
                    f"Missing required input for {version}"
                )

            source_hashes[source_name] = sha256_file(source)

            original = json.loads(evidence.read_text(encoding="utf-8"))
            valid, supplied, calculated = verify_embedded_hash(original)

            record(
                f"{version}_baseline_embedded_hash",
                valid,
                {"recorded": supplied, "calculated": calculated},
            )
            if not valid:
                raise RuntimeError(
                    f"{version} baseline embedded hash mismatch"
                )

            baseline[version] = original
            shutil.copy2(source, candidate / source_name)

        receipt["source_sha256"] = source_hashes
        receipt["baseline_evidence_sha256"] = {
            evidence_name: sha256_file(ROOT / "evidence" / evidence_name)
            for _, _, evidence_name in VERSIONS
        }

        reproduced = {}

        for version, source_name, evidence_name in VERSIONS:
            print(f"\n===== REPRODUCING {version} =====")

            command = [
                sys.executable,
                "-I",
                str(candidate / source_name),
            ]

            process = subprocess.run(
                command,
                cwd=candidate,
                capture_output=True,
                text=True,
                timeout=120,
            )

            output_path = candidate_evidence / evidence_name

            version_record = {
                "version": version,
                "source": source_name,
                "command": command,
                "return_code": process.returncode,
                "stdout": process.stdout,
                "stderr": process.stderr,
                "generated_evidence": str(output_path),
            }
            receipt["versions"].append(version_record)

            print(process.stdout.rstrip())
            if process.stderr.strip():
                print("STDERR:", process.stderr.rstrip())

            if process.returncode != 0:
                record(f"{version}_execution", False, process.returncode)
                raise RuntimeError(f"{version} execution failed")

            if not output_path.is_file():
                record(f"{version}_evidence_created", False)
                raise RuntimeError(
                    f"{version} did not create its expected evidence"
                )

            generated = json.loads(
                output_path.read_text(encoding="utf-8")
            )
            reproduced[version] = generated

            valid, supplied, calculated = verify_embedded_hash(generated)
            record(
                f"{version}_generated_embedded_hash",
                valid,
                {"recorded": supplied, "calculated": calculated},
            )
            if not valid:
                raise RuntimeError(
                    f"{version} generated evidence hash mismatch"
                )

            status = generated.get(
                "result", generated.get("overall_result")
            )
            baseline_status = baseline[version].get(
                "result", baseline[version].get("overall_result")
            )

            passed = status == "PASS" and baseline_status == "PASS"
            record(
                f"{version}_simulation_status",
                passed,
                {
                    "reproduced": status,
                    "recorded_baseline": baseline_status,
                },
            )
            if not passed:
                raise RuntimeError(
                    f"{version} did not reproduce a PASS status"
                )

            matches = (
                stable_view(generated) == stable_view(baseline[version])
            )
            record(
                f"{version}_stable_output_matches_baseline",
                matches,
            )
            if not matches:
                raise RuntimeError(
                    f"{version} stable output differs from baseline"
                )

            version_record["generated_evidence_sha256"] = (
                sha256_file(output_path)
            )
            version_record["embedded_hash_valid"] = valid
            version_record["stable_output_matches_baseline"] = matches

        # Verify the cross-version evidence dependencies.
        v03_hash = reproduced["v0.3"]["sha256"]
        v04_previous = reproduced["v0.4"].get(
            "previous_evidence_sha256"
        )
        record(
            "v0.4_links_to_reproduced_v0.3",
            v04_previous == v03_hash,
            {"v0.3_embedded_hash": v03_hash,
             "v0.4_previous_hash": v04_previous},
        )
        if v04_previous != v03_hash:
            raise RuntimeError("v0.4 to v0.3 evidence chain mismatch")

        v04_path = candidate_evidence / "simulation_v04.json"
        v04_file_hash = sha256_file(v04_path)
        v051_previous = reproduced["v0.5.1"].get(
            "previous_evidence", {}
        ).get("sha256_of_original_file_bytes")

        record(
            "v0.5.1_links_to_reproduced_v0.4_bytes",
            v051_previous == v04_file_hash,
            {"v0.4_file_sha256": v04_file_hash,
             "v0.5.1_previous_hash": v051_previous},
        )
        if v051_previous != v04_file_hash:
            raise RuntimeError("v0.5.1 to v0.4 evidence chain mismatch")

    except Exception as exc:
        failed = True
        receipt["execution_error"] = f"{type(exc).__name__}: {exc}"
        print("\nREPRODUCTION_STOP:", receipt["execution_error"])

    finally:
        receipt["overall_result"] = (
            "FAIL" if failed or any(
                item["result"] == "FAIL" for item in receipt["checks"]
            ) else "PASS"
        )
        receipt["completion_utc"] = datetime.now(
            timezone.utc
        ).isoformat()

        with receipt_path.open("x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=2)
            handle.write("\n")

        print("\n===== REPRODUCTION RECEIPT =====")
        print("RESULT:", receipt["overall_result"])
        print("RUN_DIRECTORY:", run_dir)
        print("RECEIPT:", receipt_path)
        print("ORIGINAL_SOURCE_MODIFIED: NO")
        print("ORIGINAL_EVIDENCE_MODIFIED: NO")
        print("PRODUCTION_AUTHORIZED: NO")

    return 1 if receipt["overall_result"] != "PASS" else 0


if __name__ == "__main__":
    raise SystemExit(main())
