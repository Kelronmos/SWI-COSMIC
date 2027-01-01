#!/usr/bin/env python3
"""
SWI-COSMIC v0.1
Signal-based 2D spatial reconstruction.

SIMULATION ONLY.
No hardware, spacecraft or production authority.
"""

import json
import math
import hashlib
from datetime import datetime, timezone
from pathlib import Path

C = 299_792_458.0

# Known reference positions, in metres.
SPACE_S = {
    "BEACON_1": (0.0, 0.0),
    "BEACON_2": (20.0, 0.0),
    "BEACON_3": (0.0, 20.0),
}

# Simulated Space-N ground-truth position.
SPACE_N_TRUE = (12.0, 8.0)


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def solve_position(ranges):
    """Solve ideal 2D trilateration using three non-collinear anchors."""

    anchors = list(SPACE_S.values())
    (x1, y1), (x2, y2), (x3, y3) = anchors
    r1, r2, r3 = ranges

    a = 2 * (x2 - x1)
    b = 2 * (y2 - y1)
    c = 2 * (x3 - x1)
    d = 2 * (y3 - y1)

    e = r1**2 - r2**2 + x2**2 + y2**2 - x1**2 - y1**2
    f = r1**2 - r3**2 + x3**2 + y3**2 - x1**2 - y1**2

    determinant = a * d - b * c

    if abs(determinant) < 1e-12:
        raise ValueError("Reference geometry is degenerate.")

    x = (e * d - b * f) / determinant
    y = (a * f - e * c) / determinant

    return x, y


def main():
    measurements = []

    for name, beacon in SPACE_S.items():
        actual_distance = distance(SPACE_N_TRUE, beacon)

        # Simulated two-way signal travel time.
        round_trip_seconds = 2 * actual_distance / C

        # Recover distance from measured round-trip time.
        measured_distance = C * round_trip_seconds / 2

        measurements.append({
            "reference": name,
            "round_trip_seconds": round_trip_seconds,
            "measured_distance_m": measured_distance,
        })

    ranges = [m["measured_distance_m"] for m in measurements]
    reconstructed = solve_position(ranges)

    error = distance(reconstructed, SPACE_N_TRUE)

    report = {
        "schema": "swi-cosmic-v0.1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "IDEAL_SIMULATION",
        "space_n_ground_truth_m": SPACE_N_TRUE,
        "space_s_references_m": SPACE_S,
        "measurements": measurements,
        "space_n_reconstructed_m": reconstructed,
        "position_error_m": error,
        "result": "PASS" if error < 1e-6 else "FAIL",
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

    destination = output / "simulation_v01.json"

    if destination.exists():
        raise FileExistsError(
            "Evidence already exists. Preserve original."
        )

    destination.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nSWI-COSMIC v0.1")
    print("==========================")
    print("SPACE-N TRUE:", SPACE_N_TRUE)
    print("SPACE-N CALCULATED:", reconstructed)
    print("POSITION ERROR:", error, "metres")
    print("RESULT:", report["result"])
    print("HARDWARE:", report["hardware_execution"])
    print("PRODUCTION:", report["production_authorized"])
    print("EVIDENCE:", destination)


if __name__ == "__main__":
    main()
