# SWI-COSMIC Independent Reproduction Framework

## Purpose
Reproduce the five published simulation versions in a separate candidate directory while preserving original source and evidence.

## Execution
From the repository root, run:

    python reproduction/reproduce.py

The runner is intended to copy the five source files into a new candidate directory outside this repository, start with an empty candidate evidence directory, and execute the versions sequentially. The v0.4 and v0.5.1 stages depend on evidence produced by earlier stages.

## Outputs
Each run should create a unique directory under:

    ../SWI-COSMIC-REPRODUCTION/

The run receipt should record source and evidence hashes, execution results, comparisons, and limitations. Failed runs and receipts must be retained.

## Safety and limitations
This is filesystem isolation, not a security sandbox. Copied Python code executes with the current user's permissions. Review the runner and its subprocess commands before execution.

Simulation reproduction does not establish physical validation, scientific correctness, independent verification, ISO conformity, or production readiness. Hardware and physical-signal execution are not authorized by this framework.

Original repository evidence must remain unchanged. Never overwrite or delete original evidence or failed candidate records.
