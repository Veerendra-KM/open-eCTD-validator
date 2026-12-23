# FDA eCTD v4.0 2027-effective submission-history criteria audit

**Review date:** 2026-12-23  
**Source:** FDA Specifications for eCTD v4.0 Validation Criteria, version 1.7 (October 2026)  
**Regional implementation source:** FDA eCTD v4.0 Module 1 Implementation Guide v1.9 (August 2026)  
**Effective date for criteria below:** 2027-01-16

## 1. Source baseline

The FDA standards page lists:
- FDA Regional eCTD v4.0 Module 1 IG v1.9, support beginning 2026-09-28.
- FDA Regional CV package v1.2, support beginning 2026-09-28.
- FDA Specifications for eCTD v4.0 Validation Criteria v1.7, support beginning 2026-10-16.
- Criteria v1.7 updates the effective dates for eCTD4-084/-085 and US-eCTD4-560 through -564.

Sources:
- [FDA eCTD v4.0 and Regional M1 standards/version history](https://www.fda.gov/drugs/electronic-regulatory-submission-and-review/ectd-submission-standards-ectd-v40-and-regional-m1)
- [FDA October 2026 Validation Criteria v1.7 PDF](https://www.fda.gov/media/194434/download?attachment=)
- [FDA Regional Module 1 IG v1.9 PDF](https://www.fda.gov/media/194432/download?attachment=)

## 2. Future-effective rule set

The following rules have an effective date of **2027-01-16** in the October 2026 criteria. They must not be executed as currently effective checks before that date.

| Rule | Severity | Source requirement | Main evidence dependency |
|---|---|---|---|
| US-eCTD4-560 | Warning | Certain Submission Unit Types (application, original, report, correspondence) may be used only once per regulatory activity | Complete application history and authoritative submission-unit-type classification |
| US-eCTD4-561 | High Error | Submission-type values must remain the same across all sequences in a regulatory activity | Complete history, activity identity and submission-type code/codeSystem |
| US-eCTD4-562 | High Error | A Submission identifier starting a new regulatory activity must be unique within the application | Complete history and distinction between new versus continuing activity |
| US-eCTD4-563 | High Error | All sequences in a regulatory activity must reference the same unique Submission identifier; v3.2.2 sequence number is supplied only in the first v4.0 message for an open activity | Complete history, submission ID item list, legacy OID/sequence mapping and activity classification |
| US-eCTD4-564 | High Error | Sender-defined keyword with the same code/codeSystem must retain the same display name across grouped applications and throughout each application's lifecycle | Grouped-application membership, keyword-definition history and complete history |

The criteria PDF describes 560 at printed page 20 and 561-563 at printed pages 34-35; 564 is at printed page 47. The effective date is 2027-01-16 for all five.

## 3. FDA implementation semantics relevant to the parser

FDA Module 1 IG v1.9 states:
- A Submission element describes the regulatory activity within an application.
- Its XML location is `submissionUnit/componentOf1/submission`.
- A new v4.0 regulatory activity uses one Submission identifier item containing a UUID.
- Continuing an open regulatory activity initiated in v3.2.2 uses a Submission identifier with both a v4 UUID and a legacy FDA OID namespace plus the original v3.2.2 sequence number in `extension`.
- Subsequent submissions to an open activity reference the established UUID.
- Multiple Submission elements are accepted only for grouped submissions.

These semantics make it unsafe to collapse a Submission identifier to a single root string or to assume one Submission element per message.

## 4. Parser foundation added

The v4 message model now exposes an ordered `submissions` collection on each Submission Unit. Each Submission preserves:
- Every `id/item` identifier in source order, including root and optional extension.
- The Submission code and codeSystem pair.
- Multiple Submission elements in grouped-submission messages.

Regression tests cover a new v4 UUID, the dual UUID plus legacy OID/sequence representation, and multiple Submission elements. This is a data-model/parser foundation only. It does not yet implement or activate US-eCTD4-560 through -564.

## 5. Activation and implementation gates

Before activating these rules:
1. Confirm the 2027-01-16 effective date in the live FDA standards source at release time.
2. Pin the FDA CV v1.2 submission-unit-type vocabulary and map the exact codes that start or continue regulatory activities.
3. Establish activity grouping from Submission identifiers and complete admitted history, not from filenames or sequence folder guesses.
4. Add source-derived fixtures for new activities, continuations, open v3.2.2 activities, grouped submissions and ambiguous/missing history.
5. Implement 560-563 over the admitted application history and 564 over grouped-application keyword-definition history.
6. Add an effective-date gate so future-effective rules remain scheduled/inactive until 2027-01-16 and profile release configuration is refreshed.
7. Verify through the FDA profile pipeline, reports and full CI.

## 6. Status

**Parser foundation:** implemented in this change.  
**US-eCTD4-560 through -564:** planned/scheduled, not yet implemented as executable FDA checks.  
**Effective status as of 2026-12-23:** future-effective, not active.
