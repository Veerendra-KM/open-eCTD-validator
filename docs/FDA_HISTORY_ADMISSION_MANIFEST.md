# FDA v4 application-history admission manifest

## Purpose and boundary

The FDA activity-history checks must not treat a locally discovered folder tree as proof of the complete history transmitted to FDA. This manifest provides an explicit operator-attested inventory and verifies that the declared message files are present, unchanged, and exactly match the local `submissionunit.xml` inventory.

A successful admission proves consistency with the supplied attestation. It does **not** independently prove that the attestation contains every FDA-transmitted sequence. The completeness assertion must be supported by the sponsor's controlled archive/export and quality procedures.

The current API is an admission foundation. It is not yet a substitute for integrating the admission result into the FDA 560/561 public validation path.

## Manifest location and format

Save the manifest inside the selected submission root, for example as `fda-history-manifest.json`.

```json
{
  "schema_version": 1,
  "application_id": "FDA application identity",
  "history_complete": true,
  "attested_by": "Quality reviewer or controlled process identity",
  "attested_at": "2026-12-23T10:00:00+05:30",
  "evidence_reference": "Controlled archive/export record identifier",
  "messages": [
    {
      "path": "0001/submissionunit.xml",
      "sequence_number": 1,
      "sha256": "64-character-lowercase-hex-sha256"
    }
  ]
}
```

Required fields:
- `schema_version`: integer `1`.
- `application_id`: non-empty application identity.
- `history_complete`: must be the Boolean value `true`.
- `attested_by`, `attested_at`, `evidence_reference`: non-empty provenance fields.
- `messages`: non-empty array of message records.
- Each message record requires a root-relative `path`, non-negative integer `sequence_number`, and 64-character SHA-256 digest.

The manifest path and each declared message must remain inside the selected submission root. Symbolic-link message files are rejected. Duplicate paths, malformed records, invalid hashes, sequence-folder mismatches, missing files, changed bytes, and undeclared local Submission Unit files prevent admission.

## Creating the SHA-256 inventory

Generate a SHA-256 digest from the exact bytes of each `submissionunit.xml` file. Example commands:

PowerShell:
```powershell
Get-FileHash .\0001\submissionunit.xml -Algorithm SHA256
```

macOS/Linux:
```bash
sha256sum ./0001/submissionunit.xml
```

Copy the resulting digest into the corresponding manifest record. Do not normalize, reformat, or resave the XML after hashing. Any byte change requires a newly generated digest and a controlled re-attestation.

## Controlled operator workflow

1. Obtain the application history from the sponsor's controlled archive or other approved source.
2. Reconcile the export against the submission/transmission record so the operator can justify that the population is complete.
3. Place the exact message files under the selected submission root without altering their bytes.
4. Generate one manifest record per message and compute each SHA-256 digest.
5. Record the application identity, attesting person or controlled process, timestamp, and evidence reference.
6. Have the required quality reviewer verify the population and provenance under the sponsor's procedures.
7. Run admission. Investigate every issue; do not override an issue by editing the manifest without regenerating the controlled evidence.
8. Retain the manifest and referenced source evidence with the validation run record.

## API

```python
from open_ectd_validator.v4.fda_history_admission import admit_fda_v4_history

admission = admit_fda_v4_history(
    submission_root="/path/to/application",
    manifest_path="/path/to/application/fda-history-manifest.json",
)

if not admission.admitted:
    for issue in admission.issues:
        print(issue.code, issue.message)
```

The result includes the application identity, admitted message paths, sequence numbers, attestation fields, and structured issues. A non-admitted result must not be used to execute history-wide FDA checks.

## Known limitations

- The manifest is an operator assertion, not a digital signature or independent FDA transmission receipt.
- The current implementation verifies local inventory equality and file hashes, but cannot authenticate the attester or evidence reference.
- The current implementation does not independently reconcile the manifest to FDA gateway acknowledgements or a trusted submission archive.
- The admission foundation must still be wired into the actual FDA criteria 560/561 handler and public validation path. Until then, the existing criterion handlers must not be described as admission-gated.
- Admission alone does not establish semantic correctness of the XML, activity grouping, identifier continuity, or rule compliance.

## Acceptance tests

The focused test module covers positive admission, missing completeness attestation, undeclared local messages, changed bytes, sequence-folder mismatch, missing/out-of-root manifests, duplicate paths, malformed JSON and top-level shape, traversal paths, invalid SHA-256 values, missing attestation fields, and symbolic-link message rejection where supported.
