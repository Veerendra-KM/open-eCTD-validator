"""Independent eCTD v4.0 infrastructure.

This package deliberately does not import or reuse v3.2.2 validators.
Authority-specific regulatory rules remain separate from the harmonized
ICH message schema and controlled-vocabulary packages.
"""

from .application_history import (
    HISTORY_CONTRACT_VERSION,
    V4ApplicationHistory,
    V4ApplicationSnapshot,
    V4HistoryIssue,
    V4HistoryBaseline,
    V4HistoryProvenance,
    V4JsonlSnapshotStore,
    V4HistoryStoreComparison,
    build_application_history,
    compare_application_snapshots,
    snapshot_message,
    validate_snapshot_integrity,
)
from .sequence_identity import validate_v4_sequence_identity_history
from .context_lifecycle import (
    V4ContextEvent,
    V4ContextLifecycleProjection,
    project_current_contexts,
    project_admitted_application_history,
)
from .history_replay import (
    V4ArchivedApplicationHistory,
    load_archived_application_history,
)
from .keyword_definition_history import (
    V4KeywordDefinitionHistoryEvent,
    V4KeywordDefinitionHistoryReport,
    audit_keyword_definition_history,
)
from .history_admission import (
    V4HistoryAdmission,
    V4SnapshotVerification,
    admit_verified_history_snapshot,
    build_source_verified_application_history,
    verify_history_snapshot_source,
)
from .history_review import (
    REVIEW_DECISION_SCHEMA_VERSION,
    V4HistoryReviewDecision,
    V4HistoryReviewDecisionStore,
    create_review_decision,
    validate_review_decision,
)
from .history_discovery import (
    V4DossierDiscovery,
    V4DiscoveryIssue,
    discover_v4_message_paths,
)
from .vocabulary_change_intelligence import (
    ReviewDecision,
    build_vocabulary_change_report,
    export_change_report_csv,
    export_change_report_json,
)
from .oid_registry import (
    OIDRegistration,
    OIDRegistry,
    VocabularyChange,
    VocabularyComparison,
    compare_vocabularies,
    load_oid_registry,
)
from .coverage import (
    build_v4_rule_coverage_report,
    render_v4_rule_coverage_markdown,
    write_v4_rule_coverage_reports,
)
from .ich_cv_package import (
    ICHCVFinding,
    ICHCVPackage,
    load_ich_cv_package,
    validate_ich_cv_message,
)
from .controlled_vocabulary import (
    V4VocabularyRegistry,
    Vocabulary,
    VocabularyFinding,
    import_genericode,
)
from .lifecycle import (
    V4Finding,
    V4LifecycleEvent,
    V4LifecycleResult,
    V4RelationshipResult,
    analyze_v4_lifecycle,
    analyze_v4_relationships,
    validate_v4_history_rules,
)

from .legacy_context_crosswalk import (
    V3LegacyContextEquivalenceEvidence,
    V3LegacyContextEquivalenceResult,
    evaluate_legacy_context_equivalence,
)

from .legacy_leaf_history import (
    V4LegacyLeafFindingEvidence,
    V4LegacyLeafHistoryEvaluation,
    evaluate_v4_admitted_history_with_legacy_leaf_bridge,
)

from .history_context import (
    V4AdmittedHistoryContext,
    V4AdmittedHistoryEvaluation,
    V4AdmittedHistoryItem,
    V4HistoryFindingEvidence,
    build_admitted_history_context,
    evaluate_v4_admitted_history,
    evaluate_v4_scoped_admitted_history,
    evaluate_v4_registered_scoped_admitted_history,
)

from .fda_cv_validation import (
    FDACVApplicability,
    FDASubmissionUnitTypeFinding,
    load_fda_cv_applicability,
    validate_us_ectd4_502,
)
from .package_validation import (
    V4PackageFinding,
    validate_v4_submission_package,
    validate_pmda_jp_v4_package,
)
from .message_parser import (
    parse_v4_message,
    validate_and_parse_v4_message,
)

from .fda_sample_inventory import (
    FDA_SAMPLE_INVENTORY_SCHEMA,
    export_fda_sample_inventory_json,
)
from .fda_sample_archive import (
    FDAArchiveInspection,
    FDAArchiveIssue,
    FDAArchiveMember,
    FDASampleDeclaration,
    FDASampleMessage,
    inspect_fda_sample_archive,
)
from .rule_engine import (
    V4RuleDefinition,
    V4RuleEngineResult,
    V4RuleFinding,
    load_v4_rule_catalog,
    validate_v4_ich_rules,
)
from .regression import (
    V4RegressionCaseResult,
    V4RegressionSuiteResult,
    run_v4_regression_suite,
)
from .fda_activity_history import (
    load_admitted_fda_activity_projection,
    project_source_verified_fda_activity_history,
)
from .pmda_criterion_151 import (
    PMDA151Evaluation,
    evaluate_pmda_criterion_151,
    evaluate_pmda_criterion_151_from_admitted_history,
)
from .models import (
    V4ContextOfUse,
    V4DocumentReference,
    V4Identifier,
    V4KeywordDefinition,
    V4KeywordValue,
    V4Message,
    V4SubmissionUnit,
)
from .schema import (
    V4SchemaPackage,
    inspect_schema_package,
    load_v4_schema,
    validate_v4_message,
    validate_v4_message_with_package,
)
from .vocabulary_mapping import (
    V4VocabularyFieldMapping,
    V4VocabularyValidationFinding,
    load_v4_vocabulary_field_mappings,
    validate_v4_message_vocabularies,
)


from .regional_history_profiles import (
    BUILTIN_V4_REGIONAL_HISTORY_PROFILES,
    V4RegionalHistoryProfile,
    V4RegionalHistoryProfileRegistry,
    build_v4_registered_history_scope,
    resolve_v4_regional_history_profile,
)
from .regional_history_scope import (
    V4HistoryPopulation,
    V4RegionalHistoryScope,
    V4RegionalHistoryScopeDecision,
    evaluate_v4_regional_history_scope,
)

from .jp_cv_package import (
    JapanOIDRegistration,
    JapanOIDSelection,
    select_pmda_oid_for_application,
)
from .jp_cv_package import (
    JapanCodeSet,
    JapanCVFinding,
    JapanCVPackage,
    load_pmda_japan_cv_package,
    validate_pmda_japan_cv_message,
    validate_pmda_context_keyword_matrix,
)

__all__ = [
    "FDA_SAMPLE_INVENTORY_SCHEMA",
    "export_fda_sample_inventory_json",
    "FDAArchiveInspection",
    "FDAArchiveIssue",
    "FDAArchiveMember",
    "FDASampleDeclaration",
    "FDASampleMessage",
    "inspect_fda_sample_archive",
    "HISTORY_CONTRACT_VERSION",
    "V4ContextEvent",
    "V4ContextLifecycleProjection",
    "project_current_contexts",
    "project_admitted_application_history",
    "select_pmda_oid_for_application",
    "JapanOIDSelection",
    "JapanOIDRegistration",
    "load_archived_application_history",
    "V4ArchivedApplicationHistory",
    "validate_pmda_context_keyword_matrix",
    "validate_pmda_japan_cv_message",
    "load_pmda_japan_cv_package",
    "JapanCVPackage",
    "JapanCVFinding",
    "JapanCodeSet",
    "V4KeywordDefinitionHistoryEvent",
    "V4KeywordDefinitionHistoryReport",
    "audit_keyword_definition_history",
    "V4HistoryPopulation",
    "V4RegionalHistoryScope",
    "V4RegionalHistoryScopeDecision",
    "evaluate_v4_regional_history_scope",
    "evaluate_v4_scoped_admitted_history",
    "evaluate_v4_registered_scoped_admitted_history",
    "V4RegionalHistoryProfile",
    "V4RegionalHistoryProfileRegistry",
    "BUILTIN_V4_REGIONAL_HISTORY_PROFILES",
    "build_v4_registered_history_scope",
    "resolve_v4_regional_history_profile",
    "V4ApplicationHistory",
    "V4ApplicationSnapshot",
    "V4HistoryIssue",
    "V4HistoryBaseline",
    "V4HistoryProvenance",
    "V4JsonlSnapshotStore",
    "V4HistoryStoreComparison",
    "V4DossierDiscovery",
    "V4DiscoveryIssue",
    "build_application_history",
    "compare_application_snapshots",
    "discover_v4_message_paths",
    "snapshot_message",
    "validate_snapshot_integrity",
    "validate_v4_sequence_identity_history",
    "REVIEW_DECISION_SCHEMA_VERSION",
    "V4HistoryReviewDecision",
    "V4HistoryReviewDecisionStore",
    "create_review_decision",
    "validate_review_decision",
    "ReviewDecision",
    "build_vocabulary_change_report",
    "export_change_report_csv",
    "export_change_report_json",
    "OIDRegistration",
    "OIDRegistry",
    "VocabularyChange",
    "VocabularyComparison",
    "compare_vocabularies",
    "load_oid_registry",
    "FDACVApplicability",
    "FDASubmissionUnitTypeFinding",
    "load_fda_cv_applicability",
    "validate_us_ectd4_502",
    "ICHCVFinding",
    "ICHCVPackage",
    "load_ich_cv_package",
    "validate_ich_cv_message",
    "V3LegacyContextEquivalenceEvidence",
    "V3LegacyContextEquivalenceResult",
    "evaluate_legacy_context_equivalence",
    "V4LegacyLeafFindingEvidence",
    "V4LegacyLeafHistoryEvaluation",
    "evaluate_v4_admitted_history_with_legacy_leaf_bridge",
    "V4ContextOfUse",
    "V4DocumentReference",
    "V4Finding",
    "V4Identifier",
    "V4KeywordDefinition",
    "V4KeywordValue",
    "V4LifecycleEvent",
    "V4LifecycleResult",
    "V4Message",
    "build_v4_rule_coverage_report",
    "render_v4_rule_coverage_markdown",
    "write_v4_rule_coverage_reports",
    "V4PackageFinding",
    "V4RelationshipResult",
    "V4RegressionCaseResult",
    "V4RuleDefinition",
    "V4RuleEngineResult",
    "V4RuleFinding",
    "V4RegressionSuiteResult",
    "V4SchemaPackage",
    "V4SubmissionUnit",
    "V4VocabularyFieldMapping",
    "V4VocabularyRegistry",
    "V4VocabularyValidationFinding",
    "Vocabulary",
    "VocabularyFinding",
    "analyze_v4_lifecycle",
    "analyze_v4_relationships",
    "validate_v4_history_rules",
    "import_genericode",
    "inspect_schema_package",
    "load_v4_schema",
    "load_v4_rule_catalog",
    "load_v4_vocabulary_field_mappings",
    "parse_v4_message",
    "run_v4_regression_suite",
    "validate_and_parse_v4_message",
    "validate_v4_message",
    "validate_v4_ich_rules",
    "validate_v4_message_vocabularies",
    "validate_v4_message_with_package",
    "validate_v4_submission_package",
    "validate_pmda_jp_v4_package",
    "PMDA151Evaluation",
    "evaluate_pmda_criterion_151",
    "evaluate_pmda_criterion_151_from_admitted_history",
    "load_admitted_fda_activity_projection",
    "project_source_verified_fda_activity_history",
]
