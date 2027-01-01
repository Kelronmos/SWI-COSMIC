#!/usr/bin/env python3
"""
SWI-COSMIC v0.2
Noisy 3D signal-based spatial reconstruction.

SIMULATION ONLY.
"""

import json
import math
import hashlib
from pathlib import Path
from datetime import datetime, timezone

C = 299792458.0

# Six non-coplanar 3D reference locations.
SPACE_S = {
    "S1": (0., 0., 0.),
    "S2": (20., 0., 0.),
    "S3": (0., 20., 0.),
    "S4": (0., 0., 20.),
    "S5": (20., 20., 0.),
    "S6": (20., 0., 20.),
}

SPACE_N_TRUE = (12., 8., 5.)

# Deliberate round-trip timing errors, in seconds.
TIMING_NOISE = [
    0.0,
    0.4e-9,
    -0.3e-9,
    0.2e-9,
    -0.5e-9,
    0.1e-9,
]


def distance(a, b):
    return math.sqrt(sum((x-y)**2 for x, y in zip(a, b)))


def solve3(matrix, vector):
    """Gaussian elimination with partial pivoting."""

    m = [
        list(matrix[i]) + [vector[i]]
        for i in range(3)
    ]

    for col in range(3):
        pivot = max(
            range(col, 3),
            key=lambda r: abs(m[r][col])
        )

        if abs(m[pivot][col]) < 1e-12:
            raise ValueError("Singular reference geometry.")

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


def main():
    names = list(SPACE_S)
    anchors = list(SPACE_S.values())

    measurements = []

    for index, (name, beacon) in enumerate(SPACE_S.items()):
        true_distance = distance(SPACE_N_TRUE, beacon)

        ideal_round_trip = 2 * true_distance / C

        measured_round_trip = (
            ideal_round_trip + TIMING_NOISE[index]
        )

        measured_distance = C * measured_round_trip / 2

        measurements.append({
            "reference": name,
            "round_trip_seconds": measured_round_trip,
            "timing_noise_seconds": TIMING_NOISE[index],
            "measured_distance_m": measured_distance,
        })

    # Subtract the first sphere equation from the others.
    p0 = anchors[0]
    r0 = measurements[0]["measured_distance_m"]

    A = []
    b = []

    for i in range(1, len(anchors)):
        p = anchors[i]
        r = measurements[i]["measured_distance_m"]

        A.append([
            2 * (p[j] - p0[j])
            for j in range(3)
        ])

        b.append(
            r0**2 - r**2
            + sum(v*v for v in p)
            - sum(v*v for v in p0)
        )

    # Least-squares solution using normal equations.
    normal_matrix = [
        [
            sum(row[i] * row[j] for row in A)
            for j in range(3)
        ]
        for i in range(3)
    ]

    normal_vector = [
        sum(A[k][i] * b[k] for k in range(len(A)))
        for i in range(3)
    ]

    reconstructed = solve3(normal_matrix, normal_vector)

    position_error = distance(
        reconstructed, SPACE_N_TRUE
    )

    residuals = []

    for anchor, measurement in zip(anchors, measurements):
        predicted = distance(reconstructed, anchor)
        observed = measurement["measured_distance_m"]
        residuals.append(observed - predicted)

    residual_rms = math.sqrt(
        sum(x*x for x in residuals) / len(residuals)
    )

    report = {
        "schema": "swi-cosmic-v0.2",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "NOISY_3D_SIMULATION",
        "space_n_ground_truth_m": SPACE_N_TRUE,
        "space_n_reconstructed_m": reconstructed,
        "space_s_references_m": SPACE_S,
        "measurements": measurements,
        "position_error_m": position_error,
        "range_residual_rms_m": residual_rms,
        "reference_count": len(anchors),
        "result": "PASS" if position_error < 0.20 else "FAIL",
        "hardware_execution": "NOT_PERFORMED",
        "production_authorized": False,
    }

    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":")
    )

    report["sha256"] = hashlib.sha256(
        canonical.encode()
    ).hexdigest()

    output = Path(__file__).parent / "evidence"
    output.mkdir(exist_ok=True)

    destination = output / "simulation_v02.json"

    if destination.exists():
        raise FileExistsError("Evidence preservation stop.")

    destination.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nSWI-COSMIC v0.2")
    print("==========================")
    print("SPACE-N TRUE:", SPACE_N_TRUE)
    print("SPACE-N CALCULATED:", reconstructed)
    print("POSITION ERROR:", position_error, "m")
    print("RANGE RESIDUAL RMS:", residual_rms, "m")
    print("REFERENCES:", len(anchors))
    print("RESULT:", report["result"])
    print("HARDWARE: NOT_PERFORMED")
    print("PRODUCTION: NO")
    print("EVIDENCE:", destination)


if __name__ == "__main__":
    main()
