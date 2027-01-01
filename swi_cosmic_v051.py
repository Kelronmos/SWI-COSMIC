#!/usr/bin/env python3
"""
SWI-COSMIC v0.5.1
Two-way light-time and clock-model simulation.

Simulation only. No hardware, live signal, or production authority.
"""

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

C = 299_792_458.0  # Exact SI speed of light, metres per second.
TOLERANCE_SECONDS = 1e-12


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def scale(a, factor):
    return tuple(x * factor for x in a)


def norm(a):
    return math.sqrt(sum(x * x for x in a))


def distance(a, b):
    return norm(subtract(a, b))


def position_at(initial_position, velocity, time_s, reference_time_s=0.0):
    return add(
        initial_position,
        scale(velocity, time_s - reference_time_s)
    )


def bisect_root(function, low, high, iterations=120):
    f_low = function(low)
    f_high = function(high)

    if f_low == 0:
        return low
    if f_high == 0:
        return high
    if f_low * f_high > 0:
        raise ValueError("Root is not bracketed")

    for _ in range(iterations):
        middle = (low + high) / 2.0
        f_middle = function(middle)

        if abs(f_middle) < 1e-15:
            return middle

        if f_low * f_middle <= 0:
            high = middle
            f_high = f_middle
        else:
            low = middle
            f_low = f_middle

    return (low + high) / 2.0


def two_way_light_time(
    beacon_position,
    beacon_velocity,
    target_position,
    target_velocity,
    transmit_time_s
):
    """
    Beacon emits at t0.
    Target receives at t1 and immediately retransmits.
    Beacon receives the return signal at t2.

    Both objects may move during signal propagation.
    """
    if norm(beacon_velocity) >= C or norm(target_velocity) >= C:
        raise ValueError("Object speed must be below light speed")

    beacon_at_transmit = position_at(
        beacon_position, beacon_velocity, transmit_time_s
    )

    def outbound_equation(receive_time):
        target_at_receive = position_at(
            target_position, target_velocity, receive_time
        )
        travelled = C * (receive_time - transmit_time_s)
        required = distance(target_at_receive, beacon_at_transmit)
        return travelled - required

    initial_range = distance(target_position, beacon_at_transmit)
    high = transmit_time_s + max(1.0, 2.0 * initial_range / C)

    while outbound_equation(high) < 0:
        high = transmit_time_s + 2.0 * (high - transmit_time_s)

    target_receive_time = bisect_root(
        outbound_equation, transmit_time_s, high
    )

    target_at_turnaround = position_at(
        target_position, target_velocity, target_receive_time
    )

    def return_equation(return_time):
        beacon_at_return = position_at(
            beacon_position, beacon_velocity, return_time
        )
        travelled = C * (return_time - target_receive_time)
        required = distance(beacon_at_return, target_at_turnaround)
        return travelled - required

    return_high = target_receive_time + max(
        1.0,
        2.0 * distance(beacon_position, target_at_turnaround) / C
    )

    while return_equation(return_high) < 0:
        return_high = target_receive_time + 2.0 * (
            return_high - target_receive_time
        )

    beacon_receive_time = bisect_root(
        return_equation, target_receive_time, return_high
    )

    return {
        "transmit_time_s": transmit_time_s,
        "target_receive_time_s": target_receive_time,
        "beacon_receive_time_s": beacon_receive_time,
        "round_trip_seconds": beacon_receive_time - transmit_time_s,
        "outbound_residual_seconds": abs(
            outbound_equation(target_receive_time) / C
        ),
        "return_residual_seconds": abs(
            return_equation(beacon_receive_time) / C
        ),
    }


def device_clock(true_time_s, offset_s, fractional_drift):
    """
    Simplified affine clock model:
    device_time = offset + (1 + fractional_drift) * true_time
    """
    return offset_s + (1.0 + fractional_drift) * true_time_s


def recover_true_time(device_time_s, offset_s, fractional_drift):
    if 1.0 + fractional_drift <= 0:
        raise ValueError("Invalid clock rate")
    return (device_time_s - offset_s) / (1.0 + fractional_drift)


def check(condition, name, details=None):
    return {
        "test": name,
        "result": "PASS" if condition else "FAIL",
        "details": details or {}
    }


def main():
    root = Path(__file__).resolve().parent
    previous_path = root / "evidence" / "simulation_v04.json"
    destination = root / "evidence" / "simulation_v051.json"

    if not previous_path.is_file():
        raise FileNotFoundError("Required v0.4 evidence is missing")

    if destination.exists():
        raise FileExistsError("Evidence preservation stop: v0.5.1 exists")

    previous_hash = hashlib.sha256(previous_path.read_bytes()).hexdigest()

    # Test 1: stationary objects, known analytical round-trip time.
    beacon = (0.0, 0.0, 0.0)
    target = (1000.0, 0.0, 0.0)
    zero_velocity = (0.0, 0.0, 0.0)

    stationary = two_way_light_time(
        beacon, zero_velocity,
        target, zero_velocity,
        0.0
    )

    expected_stationary_time = 2.0 * 1000.0 / C
    stationary_error = abs(
        stationary["round_trip_seconds"] - expected_stationary_time
    )

    test_stationary = check(
        stationary_error < TOLERANCE_SECONDS,
        "STATIONARY_TWO_WAY_ANALYTICAL_CHECK",
        {
            "expected_round_trip_seconds": expected_stationary_time,
            "calculated_round_trip_seconds": stationary["round_trip_seconds"],
            "absolute_error_seconds": stationary_error
        }
    )

    # Test 2: both beacon and target move during signal propagation.
    moving = two_way_light_time(
        beacon_position=(0.0, 0.0, 0.0),
        beacon_velocity=(-2000.0, 1000.0, 0.0),
        target_position=(1000.0, 0.0, 0.0),
        target_velocity=(12000.0, 500.0, 0.0),
        transmit_time_s=0.0
    )

    test_moving_residuals = check(
        moving["outbound_residual_seconds"] < TOLERANCE_SECONDS
        and moving["return_residual_seconds"] < TOLERANCE_SECONDS,
        "MOVING_OBJECT_LIGHT_TIME_EQUATIONS",
        moving
    )

    # Test 3: compare full moving-object solution with a naive
    # initial-distance / c approximation. This is a comparison,
    # not an assertion that the naive approximation is always wrong.
    initial_distance = 1000.0
    naive_round_trip = 2.0 * initial_distance / C
    naive_error = abs(
        moving["round_trip_seconds"] - naive_round_trip
    )

    test_motion_effect = check(
        naive_error > 1e-10,
        "MOVEMENT_CHANGES_ROUND_TRIP_TIME",
        {
            "full_model_round_trip_seconds": moving["round_trip_seconds"],
            "initial_distance_approximation_seconds": naive_round_trip,
            "difference_seconds": naive_error
        }
    )

    # Test 4: calibrated clock offset and drift.
    clock_offset = 0.125
    clock_drift = 2.5e-6
    known_times = [0.0, 0.00001, 10.0, 1000.0]

    recovered = []
    for true_time in known_times:
        device_time = device_clock(
            true_time, clock_offset, clock_drift
        )
        recovered.append(
            recover_true_time(
                device_time, clock_offset, clock_drift
            )
        )

    max_clock_error = max(
        abs(a - b) for a, b in zip(known_times, recovered)
    )

    test_clock_calibration = check(
        max_clock_error < 1e-9,
        "CALIBRATED_CLOCK_OFFSET_AND_DRIFT",
        {
            "clock_offset_s": clock_offset,
            "fractional_drift": clock_drift,
            "maximum_recovery_error_s": max_clock_error
        }
    )

    # Test 5: a constant offset cancels in same-clock elapsed time,
    # while drift scales the measured interval.
    true_start = 10.0
    true_end = 10.25
    offset = 42.0
    drift = 1.0e-5

    raw_elapsed = (
        device_clock(true_end, offset, drift)
        - device_clock(true_start, offset, drift)
    )
    expected_raw_elapsed = (1.0 + drift) * (
        true_end - true_start
    )

    test_elapsed_clock = check(
        abs(raw_elapsed - expected_raw_elapsed) < 1e-10,
        "CLOCK_OFFSET_CANCELLATION_AND_DRIFT_EFFECT",
        {
            "true_elapsed_s": true_end - true_start,
            "device_elapsed_s": raw_elapsed,
            "expected_device_elapsed_s": expected_raw_elapsed,
            "offset_cancels": True,
            "drift_requires_calibration": True
        }
    )

    # Test 6: reject a physically invalid superluminal input.
    try:
        two_way_light_time(
            beacon, (C, 0.0, 0.0),
            target, zero_velocity,
            0.0
        )
        rejected_superluminal = False
    except ValueError:
        rejected_superluminal = True

    test_speed_guard = check(
        rejected_superluminal,
        "SUPERLUMINAL_INPUT_REJECTED"
    )

    tests = [
        test_stationary,
        test_moving_residuals,
        test_motion_effect,
        test_clock_calibration,
        test_elapsed_clock,
        test_speed_guard
    ]

    overall = (
        "PASS"
        if all(item["result"] == "PASS" for item in tests)
        else "FAIL"
    )

    report = {
        "schema": "swi-cosmic-v0.5.1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "TWO_WAY_LIGHT_TIME_AND_CLOCK_MODEL_SIMULATION",
        "tests": tests,
        "overall_result": overall,
        "previous_evidence": {
            "file": "simulation_v04.json",
            "sha256_of_original_file_bytes": previous_hash
        },
        "hardware_execution": "NOT_PERFORMED",
        "physical_signal_execution": "NOT_PERFORMED",
        "production_authorized": False,
        "limitations": [
            "All positions, velocities and timestamps are simulated.",
            "The target retransponder is assumed to respond instantaneously.",
            "The clock model is affine and does not model clock noise or temperature effects.",
            "Clock offset and drift are treated as known calibration inputs in the recovery test.",
            "No independent clock synchronization was performed.",
            "No atmospheric, plasma, gravitational or relativistic propagation corrections are included.",
            "No navigation position estimator is implemented in this version.",
            "No cryptographic beacon authentication or secure distance bounding is implemented.",
            "A passing equation test does not establish real-world ranging accuracy."
        ]
    }

    canonical = json.dumps(
        report, sort_keys=True, separators=(",", ":")
    )
    report["sha256"] = hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()

    destination.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8"
    )

    print("\nSWI-COSMIC v0.5.1")
    print("==============================")
    for item in tests:
        print(item["test"], ":", item["result"])

    print("OVERALL:", overall)
    print("HARDWARE: NOT_PERFORMED")
    print("PHYSICAL SIGNALS: NOT_PERFORMED")
    print("PRODUCTION: NO")
    print("PREVIOUS V0.4 SHA256:", previous_hash)
    print("EVIDENCE:", destination)


if __name__ == "__main__":
    main()
