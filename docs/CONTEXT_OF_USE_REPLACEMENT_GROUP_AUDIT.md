# Context of Use replacement group audit

**Repository issue:** https://github.com/Veerendra-KM/open-eCTD-validator/issues/206  
**Review date:** 2026-12-29  
**Implementation baseline:** ICH eCTD v4.0 Implementation Guide v1.7; FDA eCTD v4.0 validation criteria v1.7.

## Normative source evidence

1. ICH eCTD v4.0 Support Documentation v1.6.0, section reference **9.2.11.3.4, Replacing (Versioning) Context of Use Elements**, and **9.2.16, Approaches to Changes in Context Groups**. Replacement is allowed only for the same combination of CoU code and keyword code. The combination includes the code and code system for both the CoU and keywords. It permits one-to-one, one-to-many, many-to-one and many-to-many replacement. If the combination changes, replacement is not allowed; the old CoU is suspended and a new CoU is submitted.
   - https://admin.ich.org/sites/default/files/inline-files/eCTDv4_0_SupportDocumentation_v1_6_0.pdf
   - PDF pages 33-34 (document page numbering).
2. ICH official implementation page identifies Implementation Guide v1.7 as the latest harmonized guide endorsed June 2026 and says the package contains harmonized schema files.
   - https://ich.org/guidelines-products/estri/ich-electronic-common-technical-document-ectd-v4-0/
3. FDA eCTD v4.0 Validation Criteria v1.7, **eCTD4-025**, requires the CoU and Related CoU to have the same CoU-code and keyword-code combination (or matching v3.2.2 equivalents). **eCTD4-026** requires the related CoU identifier to reference a previously submitted active CoU identifier or v3.2.2 leaf reference.
   - https://www.fda.gov/media/194434/download?attachment=
   - PDF page 28.
4. FDA eCTD v4.0 Technical Conformance Guide v1.5, section 1.5.4, describes context groups and replacement, including the prohibited case where the group changes.
   - https://www.fda.gov/media/179700/download
   - PDF pages 10-11.

## Field mapping and runtime behavior

The v4 parser maps contextOfUse/code/@code to V4ContextOfUse.code and @codeSystem to V4ContextOfUse.code_system. Each keyword/code/@code and @codeSystem pair is retained in ordered V4ContextOfUse.keyword_pairs. relatedContextOfUse/id is mapped to related_context_of_use_ids.

The lifecycle projection builds group identity from the CoU (code, codeSystem) plus the sorted multiset of keyword (code, codeSystem) pairs. Sorting makes XML keyword order irrelevant; retaining a tuple preserves multiplicity rather than silently collapsing duplicate pairs.

For each replacement edge, it resolves the latest prior occurrence of the referenced CoU and requires that occurrence to be active. It compares exact group identities. An incomplete identity, inactive target, unknown/non-prior target, group mismatch, or attempt to replace a target already replaced in an earlier sequence returns not_evaluable.

Multiple replacement edges within the same sequence remain supported, preserving one-to-many and many-to-one forms. The implementation does not infer group equivalence from display names, keyword display values, file paths, or document titles.

## Scope and limitations

- The parser's keyword_pairs preserves complete coded pairs. Schema/business-rule validation remains responsible for rejecting malformed keyword structures before a regulatory result is treated as validated.
- The lifecycle graph accepts application histories supplied by the caller. The caller must still prove history completeness and correct application/regional scope.
- Legacy v3.2.2 Leaf-reference resolution is handled by the separate evidence-gated bridge in `legacy_leaf_history.py`. The bridge requires an application-matched legacy history index and resolves the Leaf reference as prior-active before applying the reviewed context crosswalk. When the parser supplies lossless keyword pairs, the crosswalk compares their multiplicity; the backwards-compatible mapping path remains available when pair data is absent. This bridge is not equivalent to accepting an unverified or incomplete legacy history.
- The support documentation cited above is v1.6.0; the repository-held ICH IG archive is v1.7. Exact v1.7 lifecycle clause and page references still require direct confirmation against that PDF before claiming full v1.7 verification. This implementation is source-aligned and conservative, not a claim of PMDA acceptance equivalence.

## Implementation update (2026-12-29)

PR #208 (`c2b1ce1`) closed an information-loss gap in the legacy crosswalk path: repeated `(keyword code, codeSystem)` pairs are retained and compared as a multiset. The PR and post-merge Python, container-build, and FDA reference-sync workflows passed. This is a reliability improvement to existing coverage, not an additional Appendix 2 rule or a change to the capability denominator.