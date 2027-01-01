# SWI-COSMIC
### Signal-based Spatial Reconstruction, Integrity and Two-Way Light-Time Research

[![Research implementation](https://img.shields.io/badge/status-research%20implementation-blue)](#research-status)
[![Simulation only](https://img.shields.io/badge/operation-simulation%20only-orange)](#safety-and-authority-boundaries)
[![Production](https://img.shields.io/badge/production-not%20authorized-red)](#safety-and-authority-boundaries)

**Repository:** [Kelronmos/SWI-COSMIC](https://github.com/Kelronmos/SWI-COSMIC)
**Publisher:** Trusts Motion
**Current published branch:** `main`
**Published baseline:** `bb43df6fb2bea5a337f3f153b0ed82cc81426ec1`

---

## Table of contents

| Section | Contents |
|---|---|
| [1. Overview](#1-overview) | Purpose and research scope |
| [2. Version history](#2-version-history) | Five source versions |
| [3. Repository map](#3-repository-map) | Direct links to all tracked files |
| [4. Evidence register](#4-evidence-register) | Simulation results and limitations |
| [5. Architecture and boundaries](#5-architecture-and-boundaries) | Kernel, micro-kernel, rebuild and recovery |
| [6. ISO research crosswalk](#6-iso-research-crosswalk) | ISO/IEC 42001, ISO/IEC 27001 and ISO 9001 |
| [7. Reproducibility](#7-reproducibility-and-integrity) | Reproduction and hash handling |
| [8. Verification status](#8-verification-status) | What is and is not established |
| [9. Research roadmap](#9-research-roadmap) | Next validation stages |
| [10. Governance](#10-governance-and-contribution) | Preservation and authority rules |

---

## 1. Overview

SWI-COSMIC is a research implementation exploring signal-based spatial reconstruction, measurement integrity, fault detection, two-way light-time calculations and simplified clock modelling.

The work develops through five retained Python versions:

1. Ideal two-dimensional position reconstruction.
2. Noisy three-dimensional range reconstruction.
3. Moving-target reconstruction across multiple epochs.
4. Fault injection and signal-integrity scenarios.
5. Two-way light-time calculations with a simplified clock offset and drift model.

The repository preserves versioned source files and associated JSON simulation evidence.

### Research questions

- How accurately can a simulated position be reconstructed from reference ranges?
- How do measurement noise and reference geometry affect reconstruction?
- How can inconsistent or missing reference measurements be detected?
- How does movement during signal propagation affect round-trip time?
- How do clock offset and fractional drift affect elapsed-time measurements?
- What evidence is necessary before simulated results can be treated as independently verified?

### Scope

This repository is a computational research prototype. It is not a deployed navigation system, a satellite system, a hardware ranging system, or a production-authorized control system.

---

## 2. Version history

| Version | Research development | Source | Recorded evidence |
|---|---|---|---|
| v0.1 | Ideal 2D trilateration using three references | [Python source](swi_cosmic_v01.py) | [JSON evidence](evidence/simulation_v01.json) |
| v0.2 | Noisy 3D ranging and least-squares reconstruction | [Python source](swi_cosmic_v02.py) | [JSON evidence](evidence/simulation_v02.json) |
| v0.3 | Moving 3D target, multiple epochs and velocity estimation | [Python source](swi_cosmic_v03.py) | [JSON evidence](evidence/simulation_v03.json) |
| v0.4 | Fault injection, inconsistent references and discontinuity detection | [Python source](swi_cosmic_v04.py) | [JSON evidence](evidence/simulation_v04.json) |
| v0.5.1 | Two-way light-time equations and affine clock model | [Python source](swi_cosmic_v051.py) | [JSON evidence](evidence/simulation_v051.json) |

<details>
<summary><strong>Version 0.1 — Ideal two-dimensional reconstruction</strong></summary>

The initial implementation uses three non-collinear reference positions and ideal simulated round-trip signal times.

The solver reconstructs a two-dimensional target position through trilateration.

Recorded result: `PASS`.

The recorded position error is approximately `1.78 × 10⁻¹⁵ m` in the ideal simulation.

This is a numerical result under constructed ideal conditions, not a real-world accuracy claim.

Files:
- [Source](swi_cosmic_v01.py)
- [Evidence](evidence/simulation_v01.json)

</details>

<details>
<summary><strong>Version 0.2 — Noisy three-dimensional reconstruction</strong></summary>

Introduces six non-coplanar reference locations, deliberate timing noise and a least-squares reconstruction using normal equations.

Recorded result: `PASS`.

Recorded position error: approximately `0.0571 m`.

Recorded range residual RMS: approximately `0.0210 m`.

Files:
- [Source](swi_cosmic_v02.py)
- [Evidence](evidence/simulation_v02.json)

</details>

<details>
<summary><strong>Version 0.3 — Moving target reconstruction</strong></summary>

Extends the model to five epochs and estimates position and velocity from reconstructed positions.

The recorded simulation reports:

- Maximum position error: approximately `0.00694 m`.
- Maximum velocity error: approximately `0.01208 m/s`.
- Recorded result: `PASS`.

Important limitation: the model identifies itself as a snapshot-ranging approximation. Moving-target light-time is not modelled in this version.

Files:
- [Source](swi_cosmic_v03.py)
- [Evidence](evidence/simulation_v03.json)

</details>

<details>
<summary><strong>Version 0.4 — Fault injection and integrity scenarios</strong></summary>

Introduces simulated scenarios involving:

- A single false beacon measurement.
- A missing reference beacon.
- An individual clock fault.
- A position discontinuity.

The evidence records four passing scenarios.

The common clock offset scenario is explicitly marked `NOT_TESTED`, because it is not observable without an independent clock reference.

A residual identifies an inconsistency; it does not establish malicious intent.

Files:
- [Source](swi_cosmic_v04.py)
- [Evidence](evidence/simulation_v04.json)

</details>

<details>
<summary><strong>Version 0.5.1 — Two-way light-time and clock model</strong></summary>

Introduces separate outbound and return signal propagation calculations while allowing both the beacon and target to move during propagation.

It also introduces a simplified affine clock model:

`device_time = offset + (1 + fractional_drift) × true_time`

The recorded evidence contains six passing checks:

1. Stationary two-way analytical check.
2. Moving-object light-time equations.
3. Difference from an initial-distance approximation.
4. Calibrated clock offset and drift.
5. Clock offset cancellation and drift effect.
6. Rejection of a superluminal input.

Recorded overall result: `PASS`.

This is a mathematical simulation, not physical signal validation.

Files:
- [Source](swi_cosmic_v051.py)
- [Evidence](evidence/simulation_v051.json)

</details>

---

## 3. Repository map

All links below point to files in the published `main` branch.

### Source implementations

| File | Purpose |
|---|---|
| [swi_cosmic_v01.py](swi_cosmic_v01.py) | Initial 2D reconstruction |
| [swi_cosmic_v02.py](swi_cosmic_v02.py) | Noisy 3D reconstruction |
| [swi_cosmic_v03.py](swi_cosmic_v03.py) | Moving 3D reconstruction |
| [swi_cosmic_v04.py](swi_cosmic_v04.py) | Fault injection and integrity scenarios |
| [swi_cosmic_v051.py](swi_cosmic_v051.py) | Two-way light-time and clock modelling |

### Simulation evidence

| File | Evidence focus |
|---|---|
| [simulation_v01.json](evidence/simulation_v01.json) | Ideal 2D reconstruction |
| [simulation_v02.json](evidence/simulation_v02.json) | Noisy 3D reconstruction |
| [simulation_v03.json](evidence/simulation_v03.json) | Position and velocity estimation |
| [simulation_v04.json](evidence/simulation_v04.json) | Fault injection and anomaly scenarios |
| [simulation_v051.json](evidence/simulation_v051.json) | Light-time and clock-model checks |

### Component manifests

| Manifest | Declared purpose |
|---|---|
| [kernel/manifest.json](kernel/manifest.json) | Proposed computational kernel boundary |
| [micro-kernel/manifest.json](micro-kernel/manifest.json) | Proposed minimal integrity-validation boundary |
| [rebuild/manifest.json](rebuild/manifest.json) | Controlled rebuild requirements |
| [recovery/manifest.json](recovery/manifest.json) | Evidence-preserving recovery requirements |
| [reproducible/manifest.json](reproducible/manifest.json) | Reproduction inputs and provenance requirements |

[.gitignore](.gitignore)

---

## 4. Evidence register

The following table summarises the results recorded in the committed evidence files. These are repository-reported simulation results; they have not been independently reproduced by this README.

| Version | Recorded result | Recorded measurement or checks | Important qualification |
|---|---|---|---|
| v0.1 | PASS | Position error ≈ 1.78 × 10⁻¹⁵ m | Ideal constructed inputs |
| v0.2 | PASS | Position error ≈ 0.0571 m | Deliberate timing noise |
| v0.3 | PASS | Max position error ≈ 0.00694 m; max velocity error ≈ 0.01208 m/s | Snapshot approximation |
| v0.4 | PASS | Four fault scenarios pass | Common clock offset not tested |
| v0.5.1 | PASS | Six recorded checks pass | Simplified clock model and simulated signals |

### Evidence interpretation

A `PASS` means that the recorded simulation met its declared programmed acceptance condition.

It does not mean:

- Physical measurements were obtained.
- A real beacon or target was tested.
- A real clock was independently calibrated.
- A navigation system has been validated.
- The model is free from mathematical or implementation defects.
- A safety or security claim has been independently established.

### Hash interpretation

The JSON evidence files contain an embedded `sha256` field calculated from a canonical JSON representation before the hash field is added.

The manifests also record SHA-256 values for artifact files. These are separate hash contexts and must not be treated as interchangeable.

The manifests themselves label artifact integrity as `HASH_RECORDED_NOT_INDEPENDENTLY_VERIFIED`. Independent verification remains a separate activity.

---

## 5. Architecture and boundaries

The repository contains five component manifests. They describe proposed responsibilities and constraints; they do not, by themselves, prove that the corresponding components have been implemented.

| Component | Declared responsibility | Manifest |
|---|---|---|
| Kernel | Computational inputs, outputs, provenance and uncertainty | [Kernel manifest](kernel/manifest.json) |
| Micro-kernel | Minimal integrity and input validation boundary | [Micro-kernel manifest](micro-kernel/manifest.json) |
| Rebuild | Separate, traceable rebuild candidate | [Rebuild manifest](rebuild/manifest.json) |
| Recovery | Preserve originals and isolate recovery candidates | [Recovery manifest](recovery/manifest.json) |
| Reproducibility | Record source, environment, inputs and output provenance | [Reproducibility manifest](reproducible/manifest.json) |

### Core boundaries

- A calculated result is not physical evidence.
- A simulation pass is not physical validation.
- An integrity match is not permission.
- A successful rebuild is not scientific correctness.
- Recovery does not restore execution or production authority.
- Original evidence must not be silently replaced.

The manifests explicitly state that component implementation is not established by the manifest alone.

---

## 6. ISO research crosswalk

This section is a preliminary research crosswalk. It identifies where the repository's documented work may be relevant to management-system requirements.

**It is not an ISO audit, certification, conformity assessment or declaration of implementation.**

ISO/IEC 42001 applies to AI management systems. Whether it is applicable to SWI-COSMIC as currently implemented must first be determined through a documented scope and applicability assessment. The repository currently describes numerical simulation and does not establish that it is an AI system.

### 6.1 Standards reference

| Standard | Research relevance | Reference |
|---|---|---|
| ISO/IEC 42001:2023 | AI management-system context, risk, lifecycle, data and governance, if applicable | [ISO standard page](https://www.iso.org/standard/81230.html) |
| ISO/IEC 27001:2022 | Information-security management, integrity, access, evidence and risk | [ISO standard page](https://www.iso.org/standard/27001) |
| ISO 9001:2015 | Quality management, design and development, verification, documented information and improvement | [ISO standard page](https://www.iso.org/standard/62085.html) |

### 6.2 Preliminary control crosswalk

| Standard area | Relevant repository material | Current evidence position |
|---|---|---|
| ISO/IEC 42001 — Clause 4: Context | Project purpose, research scope and limitations in this README | Scope and organisational context not formally assessed |
| ISO/IEC 42001 — Clause 5: Leadership | Governance boundaries and human accountability principles | Management commitment and assigned responsibilities not evidenced |
| ISO/IEC 42001 — Clause 6: Planning | Fault scenarios, acceptance limits and declared limitations | Formal AI risk assessment and treatment not established |
| ISO/IEC 42001 — Clause 7: Support | Versioned source, JSON evidence and manifests | Competence, resources and controlled documented-information processes not established |
| ISO/IEC 42001 — Clause 8: Operation | Simulation versions and evidence records | Operational AI lifecycle controls not established |
| ISO/IEC 42001 — Clause 9: Performance evaluation | Recorded simulation results and acceptance checks | Independent performance evaluation and management review not established |
| ISO/IEC 42001 — Clause 10: Improvement | Version progression and recovery requirements | Formal corrective-action process not established |
| ISO/IEC 27001 — Information security | Hash records, preservation rules and integrity boundaries | Formal ISMS, risk treatment and control effectiveness not established |
| ISO 9001 — Design and development | Versioned algorithms, simulation evidence and acceptance conditions | Controlled design reviews and independent validation not established |
| ISO 9001 — Documented information | Source files, manifests and JSON evidence | Formal document-control process not established |
| ISO 9001 — Improvement | Version history and declared limitations | Formal nonconformity and corrective-action process not established |

### 6.3 Relevant ISO/IEC 42001 Annex A themes

If the applicability assessment determines that ISO/IEC 42001 is relevant, the following Annex A control themes merit further research:

| Annex A theme | Possible research connection | Missing evidence to investigate |
|---|---|---|
| A.2 — Policies related to AI | Research scope, permitted use and system limitations | Approved AI policy, if applicable |
| A.3 — Internal organisation | Human accountability and review responsibilities | Assigned roles, responsibilities and escalation records |
| A.4 — Resources for AI systems | Source, simulation data and computational environment | Resource inventory and competence records |
| A.5 — Assessing impacts of AI systems | Potential consequences of inaccurate spatial calculations | Documented impact assessment, if applicable |
| A.6 — AI system life cycle | Versioning, testing, validation and change control | Lifecycle controls and documented review |
| A.7 — Data for AI systems | Simulated measurement inputs and evidence provenance | Data quality, provenance and governance records |
| A.8 — Information for interested parties | Published scope, limitations and evidence | Controlled disclosures and stakeholder communication |
| A.9 — Use of AI systems | Permitted use and limitations | Use controls and user responsibilities |
| A.10 — Third-party and customer relationships | External components or supplied data, if introduced | Supplier assessment and third-party controls |

These are thematic research connections, not claims that the listed Annex A controls are implemented or applicable.

### 6.4 ISO evidence maturity scale

Future evidence should use an explicit status rather than a general claim of compliance.

| Status | Meaning |
|---|---|
| NOT_ASSESSED | Applicability or requirement has not been assessed |
| NOT_ESTABLISHED | Available evidence does not establish implementation |
| DOCUMENTED | A policy, design or procedure has been recorded |
| IMPLEMENTED | Implementation evidence exists |
| TESTED | A defined test has been performed and recorded |
| INDEPENDENTLY_VERIFIED | A suitably independent verification has been recorded |
| NONCONFORMITY | Evidence demonstrates a failure against an applicable requirement |

**Important:** `DOCUMENTED` does not imply `IMPLEMENTED`; `TESTED` does not imply `INDEPENDENTLY_VERIFIED`; none of these statuses alone establishes certification.

### 6.5 Future ISO evidence register

A future controlled evidence register should contain at least:

| Field | Purpose |
|---|---|
| Evidence ID | Unique evidence reference |
| Standard and clause/control | Exact requirement reference and edition |
| Applicability | Applicable, not applicable, or not assessed |
| Objective | What the control is intended to achieve |
| Repository file | Direct link to source or evidence |
| SHA-256 | Identity of the referenced artifact |
| Verification method | Inspection, test, review or independent assessment |
| Result | PASS, FAIL, UNKNOWN or NOT_TESTED |
| Gap | Missing or insufficient evidence |
| Reviewer | Responsible human reviewer |
| Review date | Date of the assessment |

No ISO evidence register or formal conformity assessment is currently included in this repository. This table defines a proposed next-stage record.

---

## 7. Reproducibility and integrity

Reproduction must be conducted separately from the original evidence.

### Preservation rules

1. Preserve the published source and existing evidence.
2. Record the exact commit and input-file hashes.
3. Use a separate candidate directory for reproduction.
4. Record Python version, operating environment and dependencies.
5. Retain commands, outputs, exit status and generated evidence.
6. Compare results against declared tolerances.
7. Preserve failed reproduction attempts.
8. Do not overwrite an existing evidence file.

### Reproduction boundary

The v0.5.1 source checks for existing evidence and refuses to overwrite it. Reproduction should therefore use a separate working copy or candidate directory.

The repository has no dependency lockfile or complete toolchain manifest at this baseline. Its use of Python standard-library modules does not, by itself, establish full environment reproducibility.

### Integrity vocabulary

| Term | Meaning |
|---|---|
| Hash recorded | A digest has been written into a record |
| Hash matched | A digest was recalculated and matched the expected value |
| Reproduced | A separate execution generated a result under recorded conditions |
| Independently verified | A separate verification process confirmed the relevant claim |
| Physically validated | A controlled physical experiment supports the claim |

These terms must not be substituted for one another.

---

## 8. Verification status

### Confirmed from the published repository record

- Five versioned Python source files are present.
- Five versioned simulation evidence files are present.
- Five component manifests are present.
- The recorded evidence reports simulation results and limitations.
- The v0.5.1 source includes six programmed checks.
- The v0.5.1 evidence records all six checks as passing.
- The manifests explicitly distinguish recorded hashes from independent verification.

### Not established

- Independent reproduction of every version.
- Independent mathematical or numerical review.
- Physical signal or hardware validation.
- Real-world clock calibration.
- Secure beacon authentication.
- Secure distance bounding.
- Environmental propagation corrections.
- A production navigation estimator.
- A formal ISO management system or certification.
- Production authorization.

### Authority status

| Authority or activity | Status |
|---|---|
| Recorded software simulation | Present in repository |
| Hardware execution | NOT_PERFORMED |
| Physical signal execution | NOT_PERFORMED |
| Independent physical validation | NOT_ESTABLISHED |
| Production authorization | NO |

---

## 9. Research roadmap

| Stage | Work | Required evidence |
|---|---|---|
| 1 | Independently inspect all five source versions | Review record and source hashes |
| 2 | Independently verify JSON evidence and embedded hashes | Verification report |
| 3 | Reproduce each version in isolated candidate directories | Reproduction receipts |
| 4 | Review mathematical assumptions and numerical stability | Independent technical review |
| 5 | Test adverse geometry, noise, clock faults and edge cases | Retained regression evidence |
| 6 | Develop a formal threat and safety analysis | Risk and impact records |
| 7 | Assess ISO applicability and create a clause-level evidence register | Applicability decision and traceable evidence |
| 8 | Define physical experiment requirements separately | Approved experimental protocol |
| 9 | Conduct controlled physical validation only after separate authorization | Physical measurement records and independent review |

Each stage should preserve previous results. A new candidate must not silently replace an earlier version or inherit authority from a successful simulation.

---

## 10. Governance and contribution

### Research principles

- Preserve original evidence.
- Keep source versions identifiable.
- Distinguish simulation from physical observation.
- Record uncertainty and limitations.
- Treat missing evidence as unknown, not as a pass.
- Require independent verification for consequential claims.
- Keep recovery separate from authorization.
- Do not infer production readiness from a passing test.

### Contribution expectations

Contributions should include:

- A clear research question.
- The source version affected.
- Reproducible inputs and commands.
- Expected and actual outcomes.
- Tests and retained evidence.
- Known limitations.
- A description of any changed assumptions.

Do not delete or rewrite prior evidence to make a new result appear successful.

### Research disclaimer

SWI-COSMIC is an independent research implementation published by Trusts Motion. References to scientific methods, standards or technologies are for research and explanatory purposes. They do not imply endorsement, certification, partnership or validation by any standards body, company or external institution.

---

## Project status

**Research implementation — simulation only.**

The published repository records computational experiments and proposed component boundaries. Independent verification, physical validation, formal management-system conformity and production authorization remain separate activities.

**Proof before power.**
