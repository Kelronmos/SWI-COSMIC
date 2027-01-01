#!/usr/bin/env python3
"""SWI-COSMIC v0.4: signal integrity simulation."""

import json
import math
import hashlib
import itertools
from pathlib import Path
from datetime import datetime, timezone

C = 299792458.0
LIMIT = 0.25

SPACE_S = {
    "S1": (0., 0., 0.),
    "S2": (20., 0., 0.),
    "S3": (0., 20., 0.),
    "S4": (0., 0., 20.),
    "S5": (20., 20., 0.),
    "S6": (20., 0., 20.),
}

TRUTH = (12., 8., 5.)


def distance(a, b):
    return math.sqrt(sum((x-y)**2 for x, y in zip(a, b)))


def solve3(matrix, vector):
    m = [list(matrix[i]) + [vector[i]] for i in range(3)]

    for col in range(3):
        pivot = max(range(col, 3),
                    key=lambda r: abs(m[r][col]))

        if abs(m[pivot][col]) < 1e-10:
            raise ValueError("Singular geometry")

        m[col], m[pivot] = m[pivot], m[col]
        divisor = m[col][col]

        for j in range(col, 4):
            m[col][j] /= divisor

        for r in range(3):
            if r == col:
                continue
            factor = m[r][col]
            for j in range(col, 4):
                m[r][j] -= factor * m[col][j]

    return tuple(m[i][3] for i in range(3))


def estimate(anchors, ranges):
    x = tuple(
        sum(p[j] for p in anchors) / len(anchors)
        for j in range(3)
    )

    for _ in range(40):
        residuals = []
        jacobian = []

        for p, observed in zip(anchors, ranges):
            predicted = distance(x, p)
            if predicted < 1e-10:
                raise ValueError("Invalid geometry")

            residuals.append(observed - predicted)
            jacobian.append(tuple(
                (x[j] - p[j]) / predicted for j in range(3)
            ))

        normal = [
            [
                sum(row[i] * row[j] for row in jacobian)
                for j in range(3)
            ]
            for i in range(3)
        ]

        gradient = [
            sum(
                jacobian[k][i] * residuals[k]
                for k in range(len(anchors))
            )
            for i in range(3)
        ]

        delta = solve3(normal, gradient)
        x = tuple(x[j] + delta[j] for j in range(3))

        if distance(delta, (0., 0., 0.)) < 1e-9:
            break

    return x


def robust_position(readings):
    """Try four-reference subsets and evaluate all available ranges."""

    if len(readings) < 4:
        return None, [], "INSUFFICIENT_REFERENCES"

    best = None

    for subset in itertools.combinations(readings, 4):
        anchors = [SPACE_S[name] for name, _ in subset]
        ranges = [value for _, value in subset]

        try:
            candidate = estimate(anchors, ranges)
        except (ValueError, ZeroDivisionError):
            continue

        residuals = [
            (name, value - distance(candidate, SPACE_S[name]))
            for name, value in readings
        ]

        inliers = [
            name for name, residual in residuals
            if abs(residual) <= LIMIT
        ]

        score = (
            len(inliers),
            -sum(r*r for name, r in residuals if name in inliers)
        )

        if best is None or score > best[0]:
            best = (score, candidate, residuals, inliers)

    if best is None:
        return None, [], "GEOMETRY_FAILURE"

    _, candidate, residuals, inliers = best

    if len(inliers) < 5:
        return candidate, residuals, "INTEGRITY_UNRESOLVED"

    return candidate, residuals, "POSITION_RECONSTRUCTED"


def make_readings():
    return [
        (name, distance(TRUTH, anchor))
        for name, anchor in SPACE_S.items()
    ]


def verify_v03(path):
    report = json.loads(path.read_text(encoding="utf-8"))
    supplied = report.pop("sha256", None)

    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":")
    )

    actual = hashlib.sha256(canonical.encode()).hexdigest()

    if not supplied or supplied != actual:
        raise ValueError("Previous evidence hash mismatch")

    return supplied


def main():
    scenarios = []

    # A: False distance from one beacon.
    readings = make_readings()
    readings = [
        (n, r + 3.0 if n == "S6" else r)
        for n, r in readings
    ]

    scenarios.append(("SINGLE_FALSE_BEACON", readings))

    # B: One missing reference.
    readings = [
        item for item in make_readings() if item[0] != "S6"
    ]
    scenarios.append(("ONE_MISSING_BEACON", readings))

    # C: One reference with an individual clock error.
    readings = [
        (n, r + C * 20e-9 / 2 if n == "S5" else r)
        for n, r in make_readings()
    ]
    scenarios.append(("INDIVIDUAL_CLOCK_FAULT", readings))

    results = []

    for scenario, readings in scenarios:
        position, residuals, status = robust_position(readings)

        identified = []

        for name, residual in residuals:
            if abs(residual) > LIMIT:
                identified.append(name)

        position_error = (
            distance(position, TRUTH)
            if position is not None else None
        )

        if scenario == "ONE_MISSING_BEACON":
            passed = (
                status == "POSITION_RECONSTRUCTED"
                and position_error is not None
                and position_error < 1e-6
            )
        else:
            passed = (
                status == "POSITION_RECONSTRUCTED"
                and "S6" in identified
                if scenario == "SINGLE_FALSE_BEACON"
                else status == "POSITION_RECONSTRUCTED"
                and "S5" in identified
            )

        results.append({
            "scenario": scenario,
            "available_references": len(readings),
            "status": status,
            "position_m": position,
            "position_error_m": position_error,
            "inconsistent_references": identified,
            "result": "PASS" if passed else "FAIL",
        })

    # A common clock offset is deliberately not claimed as detectable.
    common_clock_test = {
        "scenario": "COMMON_CLOCK_OFFSET",
        "status": "NOT_OBSERVABLE_WITHOUT_INDEPENDENT_CLOCK_REFERENCE",
        "result": "NOT_TESTED",
    }

    # Verify position discontinuity independently.
    positions = [
        (12. + 0.8*t, 8. + 0.35*t, 5. + 0.1*t)
        for t in range(5)
    ]
    positions[3] = (
        positions[3][0] + 10.,
        positions[3][1],
        positions[3][2]
    )

    displacements = [
        distance(positions[i], positions[i+1])
        for i in range(4)
    ]

    maximum_allowed = 2.0
    jump_detected = any(
        d > maximum_allowed for d in displacements
    )

    jump_result = {
        "scenario": "POSITION_DISCONTINUITY",
        "displacements_m": displacements,
        "maximum_allowed_m_per_epoch": maximum_allowed,
        "status": "ANOMALY_DETECTED" if jump_detected else "NO_ANOMALY",
        "result": "PASS" if jump_detected else "FAIL",
    }

    all_results = results + [jump_result]

    passed = all(
        r["result"] == "PASS" for r in all_results
    )

    report = {
        "schema": "swi-cosmic-v0.4",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "FAULT_INJECTION_SIMULATION",
        "residual_threshold_m": LIMIT,
        "scenarios": all_results,
        "common_clock_test": common_clock_test,
        "overall_result": "PASS" if passed else "FAIL",
        "hardware_execution": "NOT_PERFORMED",
        "production_authorized": False,
        "limitations": [
            "Simulated signals only.",
            "No real clock synchronisation.",
            "No relativistic light-time correction.",
            "No cryptographic beacon authentication.",
            "Jump test uses synthetic positions.",
            "A residual identifies inconsistency, not malicious intent."
        ]
    }

    previous = Path(__file__).parent / "evidence" / "simulation_v03.json"
    report["previous_evidence_sha256"] = verify_v03(previous)

    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":")
    )
    report["sha256"] = hashlib.sha256(
        canonical.encode()
    ).hexdigest()

    destination = Path(__file__).parent / "evidence" / "simulation_v04.json"

    if destination.exists():
        raise FileExistsError("Evidence preservation stop")

    destination.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nSWI-COSMIC v0.4")
    print("==========================")

    for result in all_results:
        print(result["scenario"], ":", result["result"])
        print("STATUS:", result["status"])

    print("COMMON CLOCK:", common_clock_test["status"])
    print("OVERALL:", report["overall_result"])
    print("HARDWARE: NOT_PERFORMED")
    print("PRODUCTION: NO")
    print("EVIDENCE:", destination)


if __name__ == "__main__":
    main()
