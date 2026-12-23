from open_ectd_validator.v4 import (
    FDAArchiveInspection,
    FDAArchiveIssue,
    FDAArchiveMember,
    FDASampleDeclaration,
    FDASampleMessage,
    inspect_fda_sample_archive,
)


def test_fda_sample_archive_inspection_is_available_from_v4_public_api():
    assert callable(inspect_fda_sample_archive)
    assert FDAArchiveInspection.__name__ == "FDAArchiveInspection"
    assert FDAArchiveIssue.__name__ == "FDAArchiveIssue"
    assert FDAArchiveMember.__name__ == "FDAArchiveMember"
    assert FDASampleDeclaration.__name__ == "FDASampleDeclaration"
    assert FDASampleMessage.__name__ == "FDASampleMessage"
