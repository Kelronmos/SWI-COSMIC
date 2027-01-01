#!/usr/bin/env python3
"""
SWI-COSMIC v0.3
Moving 3D Space-N reconstruction.

SIMULATION ONLY.
"""

import json
import math
import hashlib
from pathlib import Path
from datetime import datetime, timezone

C = 299792458.0

SPACE_S = {
    "S1": (0., 0., 0.),
    "S2": (20., 0., 0.),
    "S3": (0., 20., 0.),
    "S4": (0., 0., 20.),
    "S5": (20., 20., 0.),
    "S6": (20., 0., 20.),
}

EPOCHS = [0., 1., 2., 3., 4.]

TRUE_VELOCITY = (0.8, 0.35, 0.1)

NOISE_NS = [
    [0., .04, -.03, .02, -.05, .01],
    [.02, -.03, .04, -.02, .03, -.01],
    [-.02, .03, -.04, .05, -.01, .02],
    [.01, -.04, .02, -.03, .04, -.02],
    [-.03, .02, .01, -.04, .03, .05],
]


def distance(a, b):
    return math.sqrt(sum(
        (x-y)**2 for x, y in zip(a, b)
    ))


def solve3(matrix, vector):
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
            raise ValueError("Singular geometry.")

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


def estimate_position(anchors, ranges):
    """Iterative nonlinear least-squares range solution."""

    estimate = tuple(
        sum(p[j] for p in anchors) / len(anchors)
        for j in range(3)
    )

    iterations = 0

    for iterations in range(1, 31):
        residuals = []
        jacobian = []

        for anchor, observed in zip(anchors, ranges):
            predicted = distance(estimate, anchor)

            if predicted < 1e-12:
                raise ValueError("Invalid range geometry.")

            residuals.append(observed - predicted)

            jacobian.append(tuple(
                (estimate[j] - anchor[j]) / predicted
                for j in range(3)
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

        estimate = tuple(
            estimate[j] + delta[j]
            for j in range(3)
        )

        if math.sqrt(sum(v*v for v in delta)) < 1e-10:
            break

    return estimate, iterations


def main():
    anchors = list(SPACE_S.values())
    results = []

    for epoch_index, t in enumerate(EPOCHS):
        truth = (
            12. + TRUE_VELOCITY[0] * t,
            8. + TRUE_VELOCITY[1] * t,
            5. + TRUE_VELOCITY[2] * t,
        )

        measurements = []

        for beacon_index, (name, anchor) in enumerate(
            SPACE_S.items()
        ):
            actual_distance = distance(truth, anchor)

            ideal_time = 2 * actual_distance / C

            timing_noise = (
                NOISE_NS[epoch_index][beacon_index] * 1e-9
            )

            measured_time = ideal_time + timing_noise

            measured_range = C * measured_time / 2

            measurements.append({
                "reference": name,
                "round_trip_seconds": measured_time,
                "timing_noise_seconds": timing_noise,
                "range_m": measured_range,
            })

        ranges = [m["range_m"] for m in measurements]

        estimated, iterations = estimate_position(
            anchors, ranges
        )

        position_error = distance(estimated, truth)

        residuals = [
            observed - distance(estimated, anchor)
            for observed, anchor in zip(ranges, anchors)
        ]

        residual_rms = math.sqrt(
            sum(v*v for v in residuals) / len(residuals)
        )

        results.append({
            "epoch_seconds": t,
            "ground_truth_position_m": truth,
            "estimated_position_m": estimated,
            "position_error_m": position_error,
            "range_residual_rms_m": residual_rms,
            "iterations": iterations,
            "measurements": measurements,
        })

    # Estimate velocity using consecutive reconstructed positions.
    velocity_results = []

    for i in range(len(results) - 1):
        dt = EPOCHS[i + 1] - EPOCHS[i]

        p1 = results[i]["estimated_position_m"]
        p2 = results[i + 1]["estimated_position_m"]

        estimated_velocity = tuple(
            (p2[j] - p1[j]) / dt
            for j in range(3)
        )

        velocity_error = distance(
            estimated_velocity, TRUE_VELOCITY
        )

        velocity_results.append({
            "epoch_seconds": EPOCHS[i],
            "estimated_velocity_mps": estimated_velocity,
            "true_velocity_mps": TRUE_VELOCITY,
            "velocity_error_mps": velocity_error,
        })

    max_position_error = max(
        r["position_error_m"] for r in results
    )

    max_velocity_error = max(
        r["velocity_error_mps"] for r in velocity_results
    )

    passed = (
        max_position_error < 0.10
        and max_velocity_error < 0.05
    )

    report = {
        "schema": "swi-cosmic-v0.3",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "MOVING_3D_SIMULATION",
        "space_s_references_m": SPACE_S,
        "true_velocity_mps": TRUE_VELOCITY,
        "epochs": results,
        "velocity_results": velocity_results,
        "max_position_error_m": max_position_error,
        "max_velocity_error_mps": max_velocity_error,
        "acceptance": {
            "position_error_limit_m": 0.10,
            "velocity_error_limit_mps": 0.05,
        },
        "result": "PASS" if passed else "FAIL",
        "model_limitation": (
            "Snapshot ranging approximation; "
            "moving-target light-time not modelled."
        ),
        "hardware_execution": "NOT_PERFORMED",
        "production_authorized": False,
    }

    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":")
    )

    report["sha256"] = hashlib.sha256(
        canonical.encode()
    ).hexdigest()

    destination = (
        Path(__file__).parent
        / "evidence"
        / "simulation_v03.json"
    )

    if destination.exists():
        raise FileExistsError("Evidence preservation stop.")

    destination.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nSWI-COSMIC v0.3")
    print("==========================")
    print("EPOCHS:", len(results))
    print("MAX POSITION ERROR:", max_position_error, "m")
    print("MAX VELOCITY ERROR:", max_velocity_error, "m/s")
    print("RESULT:", report["result"])
    print("HARDWARE: NOT_PERFORMED")
    print("PRODUCTION: NO")
    print("EVIDENCE:", destination)


if __name__ == "__main__":
    main()
