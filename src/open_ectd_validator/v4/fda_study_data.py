"""Scoped FDA US-eCTD4-554 Study Id to Trial Summary consistency pre-check."""
from __future__ import annotations
from pathlib import Path
from urllib.parse import unquote, urlsplit
from lxml import etree
from ..models import Finding
from ..rule_engine import RuleHandlerOutcome

_STUDY_KEYWORD_TYPE = "ich_keyword_type_8"
_STUDY_KEYWORD_TYPE_OID = "2.16.840.1.113883.3.989.2.2.1.5.2"

def _parse_xml(path: Path):
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, recover=False, huge_tree=False)
    return etree.parse(str(path), parser)

def _pair(node):
    code_node = node
    if etree.QName(node).localname != "code":
        nested = node.xpath("./*[local-name()='code']")
        if nested:
            code_node = nested[0]
    code, oid = (code_node.get("code") or "").strip(), (code_node.get("codeSystem") or "").strip()
    return (code, oid) if code and oid else None

def _safe_reference(sequence_root: Path, raw: str):
    parsed = urlsplit(raw)
    if parsed.scheme or parsed.netloc or raw.startswith("//"):
        return None
    relative = Path(unquote(parsed.path).replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts:
        return None
    current = sequence_root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return None
    try:
        resolved = current.resolve(strict=True)
        resolved.relative_to(sequence_root.resolve())
    except (OSError, ValueError):
        return None
    return resolved if resolved.is_file() else None

def _study_ids(application):
    found = []
    for definition in application.xpath(".//*[local-name()='keywordDefinition']"):
        types = definition.xpath("./*[local-name()='code']")
        if len(types) != 1:
            continue
        if ((types[0].get("code") or "").strip() != _STUDY_KEYWORD_TYPE
            or (types[0].get("codeSystem") or "").strip() != _STUDY_KEYWORD_TYPE_OID):
            continue
        for item in definition.xpath("./*[local-name()='value']/*[local-name()='item']"):
            pair = _pair(item)
            if pair and pair not in found:
                found.append(pair)
    return found

def _read_xpt(path: Path):
    try:
        import pyreadstat
        frame, _metadata = pyreadstat.read_xport(str(path), metadataonly=False)
    except Exception as exc:
        return set(), f"XPT could not be read: {type(exc).__name__}: {exc}"
    columns = {str(name).upper(): name for name in frame.columns}
    selected = [columns[name] for name in ("STUDYID", "SPREFID") if name in columns]
    if not selected:
        return set(), "Trial Summary XPT contains neither STUDYID nor SPREFID."
    values = set()
    for column in selected:
        try:
            values.update(str(value) for value in frame[column].dropna().tolist() if str(value) != "")
        except Exception as exc:
            return set(), f"Could not read {column}: {type(exc).__name__}: {exc}"
    if not values:
        return set(), "Trial Summary STUDYID/SPREFID columns contain no non-missing values."
    return values, None

def validate_fda_v4_criterion_554(submission_root: str | Path):
    """Compare Study Id keyword values with identifiers in linked ts.xpt files."""
    package_root = Path(submission_root).expanduser().resolve()
    if not package_root.is_dir():
        return RuleHandlerOutcome("not_evaluable", detail="Selected package root is not a directory.")
    messages = sorted(p for p in package_root.rglob("*") if p.is_file() and not p.is_symlink()
                      and p.name.casefold() == "submissionunit.xml")
    if not messages:
        return RuleHandlerOutcome("not_evaluable", detail="No submissionunit.xml was found.")
    findings, unevaluable, applicable = [], [], 0
    for message in messages:
        try:
            message.resolve().relative_to(package_root)
            xml = _parse_xml(message)
        except (OSError, ValueError, etree.XMLSyntaxError) as exc:
            unevaluable.append(f"{message}: submission message could not be parsed ({exc}).")
            continue
        units = xml.xpath("//*[local-name()='submissionUnit']")
        if len(units) != 1:
            unevaluable.append(f"{message}: expected exactly one submissionUnit, found {len(units)}.")
            continue
        unit = units[0]
        contexts = unit.xpath(".//*[local-name()='contextOfUse']")
        applications = unit.xpath("./*[local-name()='componentOf1']/*[local-name()='submission']/*[local-name()='componentOf']/*[local-name()='application']")
        for application in applications:
            study_pairs = _study_ids(application)
            if not study_pairs:
                continue
            applicable += 1
            documents = {}
            for document in application.xpath("./*[local-name()='component']/*[local-name()='document']"):
                ids = document.xpath("./*[local-name()='id']")
                refs = document.xpath("./*[local-name()='text']/*[local-name()='reference']")
                if len(ids) != 1 or len(refs) != 1:
                    continue
                doc_id, raw = (ids[0].get("root") or "").strip(), (refs[0].get("value") or "").strip()
                if doc_id and raw:
                    resolved = _safe_reference(message.parent, raw)
                    if resolved:
                        documents[doc_id] = resolved
            for study_pair in study_pairs:
                linked = set()
                for context in contexts:
                    pairs = set()
                    for keyword in context.xpath("./*[local-name()='referencedBy']/*[local-name()='keyword']"):
                        codes = keyword.xpath("./*[local-name()='code']")
                        if len(codes) == 1:
                            pair = _pair(codes[0])
                            if pair:
                                pairs.add(pair)
                    if study_pair not in pairs:
                        continue
                    refs = context.xpath("./*[local-name()='derivedFrom']/*[local-name()='documentReference']/*[local-name()='id']")
                    if len(refs) != 1:
                        continue
                    target = documents.get((refs[0].get("root") or "").strip())
                    if target and target.name.casefold() == "ts.xpt":
                        linked.add(target)
                if not linked:
                    unevaluable.append(f"{message}: Study Id {study_pair[0]!r} has no safely resolved linked ts.xpt.")
                    continue
                for xpt in sorted(linked):
                    values, error = _read_xpt(xpt)
                    relative = str(xpt.relative_to(package_root))
                    if error:
                        unevaluable.append(f"{relative}: {error}")
                        continue
                    if study_pair[0] in values:
                        continue
                    findings.append(Finding(
                        rule_id="US-eCTD4-554", severity="WARNING",
                        message=("FDA validation criterion US-eCTD4-554 (Warning): "
                                 f"Study Id {study_pair[0]!r} does not exactly match any STUDYID or SPREFID "
                                 "value in the linked Trial Summary ts.xpt."),
                        path=relative,
                        recommendation=("Confirm the Trial Summary dataset is linked under the correct Study Id "
                                        "Study Title Keyword Definition. If the linkage is correct, correct "
                                        "STUDYID or SPREFID to exactly match the Study Id keyword."),
                        category="FDA eCTD v4.0 validation criterion",
                        source=("FDA Specifications for eCTD v4.0 Validation Criteria v1.7 (US-eCTD4-554); "
                                "FDA Study Data Technical Conformance Guide v6.21"),
                        technical_detail=f"study_id={study_pair[0]}; keyword_code_system={study_pair[1]}; observed_values={sorted(values)}",
                    ))
    if applicable == 0:
        return RuleHandlerOutcome("not_applicable", detail="No ICH Study Id Study Title Keyword Definition (ich_keyword_type_8) was found.")
    if unevaluable:
        return RuleHandlerOutcome("not_evaluable", findings=tuple(findings),
                                  detail="US-eCTD4-554 was not fully evaluable for: " + " | ".join(unevaluable))
    return findings
