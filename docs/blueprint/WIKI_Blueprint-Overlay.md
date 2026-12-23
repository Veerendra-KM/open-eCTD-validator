# Blueprint Overlay

The canonical, version-controlled blueprint is maintained in the [Open eCTD Validator repository](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/BLUEPRINT_OVERLAY.md).

## Purpose

This page mirrors the engineering blueprint for architecture, source-to-rule traceability, profile execution, evidence handling, promotion gates and delivery order. It is an engineering plan, not a regulatory specification, certification or authority-acceptance claim.

## Architecture and governance

The blueprint defines source intelligence, rule governance, an ICH core, regional profile adapters, a unified execution orchestrator, an evidence ledger, QMS/reviewer workflows, reporting, analytics and controlled regression fixtures.

Each executable rule must retain its authority criterion, exact profile/version, source provenance, applicability, exceptions, dependencies, implementation reference, fixtures and CI evidence. eCTD v4.0 semantics must remain separate from v3.2.2 assumptions.

## Profile execution priorities

1. ICH eCTD v4.0 core: verify current IG, schema, CV, message and lifecycle semantics.
2. PMDA Japan eCTD v4.0: complete criterion 151 source mapping and multi-file CSR evidence before expanding coverage claims.
3. FDA eCTD v4.0: map remaining criteria against the exact current FDA source release.
4. EU eCTD v4.0: distinguish final requirements from draft and pilot material.
5. TGA eCTD v4.0: keep pilot preparation separate until final regional sources are pinned.
6. Health Canada eCTD v3.2.2: continue M1, REP, controlled-value and criterion coverage against applicable sources.
7. Remaining v3.2.2 profiles: expand only with exact DTD/XSD and regional criteria provenance.

## Promotion gates

A rule is Verified only when source identity and applicability are pinned, semantics and exceptions are documented, implementation is traceable, positive/negative/boundary fixtures pass, official package checks pass where applicable, application-level execution is tested, full CI passes, and post-merge main CI passes.

Statuses distinguish Planned, In progress, Implemented (code present), Partial, Blocked on source evidence, Not evaluable, Verified and Deferred. Missing or ambiguous evidence must never be silently converted into a pass.

## Project records

- [Repository blueprint hub](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/blueprint/README.md)
- [Canonical Blueprint Overlay](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/BLUEPRINT_OVERLAY.md)
- [Regulatory Profile Registry](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/REGULATORY_PROFILE_REGISTRY.md)
- [Master Feature Register](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/MASTER_FEATURE_REGISTER.md)
- [PMDA 151 Lifecycle/Source Audit](https://github.com/Veerendra-KM/open-eCTD-validator/blob/main/docs/PMDA151_LIFECYCLE_SOURCE_AUDIT.md)

The repository documents are canonical. Update this wiki mirror whenever the repository blueprint changes. Documentation changes do not increase product capability counts.
