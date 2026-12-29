from pathlib import Path

from open_ectd_validator.v4 import fda_fillable_form as forms


class FakePage:
    def extract_text(self):
        return "DEPARTMENT OF HEALTH AND HUMAN SERVICES FORM FDA 356h"


class FakeReader:
    is_encrypted = False
    pages = [FakePage()]

    def __init__(self, path, strict=False):
        self.path = Path(path)

    def get_fields(self):
        return {"applicant": object()} if "fillable" in self.path.name else {}


def test_526_detects_fillable_356h(monkeypatch, tmp_path):
    (tmp_path / "356h_fillable.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(forms, "PdfReader", FakeReader)
    result = forms.validate_fda_v4_criterion_526(tmp_path, "NDA")
    assert result.status == "evaluated"
    assert not result.findings
    assert "356h" in result.detail


def test_526_reports_static_356h(monkeypatch, tmp_path):
    (tmp_path / "356h_static.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(forms, "PdfReader", FakeReader)
    result = forms.validate_fda_v4_criterion_526(tmp_path, "ANDA")
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-526"
    assert "interactive fillable fields" in result.findings[0].message


def test_526_selects_2252_for_annual_report(monkeypatch, tmp_path):
    class AnnualReader(FakeReader):
        pages = [type("P", (), {"extract_text": lambda self: "FORM FDA 2252"})()]
    (tmp_path / "annual-report-fillable.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(forms, "PdfReader", AnnualReader)
    result = forms.validate_fda_v4_criterion_526(tmp_path, "BLA", "annual-report")
    assert not result.findings
    assert "2252" in result.detail


def test_526_selects_1571_for_commercial_ind(monkeypatch, tmp_path):
    class INDReader(FakeReader):
        pages = [type("P", (), {"extract_text": lambda self: "FORM FDA 1571"})()]
    (tmp_path / "1571_fillable.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(forms, "PdfReader", INDReader)
    result = forms.validate_fda_v4_criterion_526(tmp_path, "Commercial IND")
    assert not result.findings
    assert "1571" in result.detail


def test_526_requires_explicit_context_and_does_not_guess(tmp_path):
    result = forms.validate_fda_v4_criterion_526(tmp_path)
    assert result.status == "not_evaluable"
    assert not result.findings


def test_526_limits_2253_to_explicit_cber_bla_context(tmp_path):
    result = forms.validate_fda_v4_criterion_526(
        tmp_path, "BLA", "promotional", "CDER"
    )
    assert result.status == "not_applicable"
    assert not result.findings
