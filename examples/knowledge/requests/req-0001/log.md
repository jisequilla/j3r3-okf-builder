# Bundle history

## 2026-11-15
* **Creation**: the projection `projections/handoff/`, deliverable and composed: what the refund status webhook must respect, composed from ADR-0001 of the domain bundle (`../../base/decisions/architecture/ADR-0001-adopt-kafka.md`) with the okf-projection skill, through a ref with `bundle: ../..` (SDR-0031); its ref hash written by `okf_projection.py --record-hashes handoff`, its version 1 delivered to team:merchant-integrations. It is not a concept: okf-lint skips it and `okf_projection.py`, run on this instance's directory, checks it.

## 2026-11-08
* **Initialization**: Request req-0001 created with okf-init in `requests/` of `../..`.
