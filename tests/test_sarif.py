import json
from pathlib import Path

from sistrum.check import Finding, Report
from sistrum.report_sarif import report_to_sarif, write_sarif_report

ROOT = Path(__file__).resolve().parent.parent
WITNESS_SCHEMA = ROOT / "schema" / "witness-report.schema.json"


def test_sarif_structure_and_error_finding_maps_to_result() -> None:
    report = Report()
    report.add(
        Finding(
            severity="error",
            code="spec_content_changed",
            message="Specification file bytes differ from the approved baseline.",
            path="specs/ledger.rt",
        )
    )
    report.add(
        Finding(
            severity="warning",
            code="vacuous_ensures_suspected",
            message="Contract static scan: vacuous_ensures_suspected",
            path="specs/ledger.rt",
        )
    )

    sarif = report_to_sarif(report)

    assert sarif["version"] == "2.1.0"
    assert sarif["$schema"] == "https://json.schemastore.org/sarif-2.1.0.json"
    assert len(sarif["runs"]) == 1
    run = sarif["runs"][0]
    driver = run["tool"]["driver"]
    assert driver["name"] == "sistrum"
    assert len(driver["rules"]) == 2
    rule_ids = {r["id"] for r in driver["rules"]}
    assert rule_ids == {"spec_content_changed", "vacuous_ensures_suspected"}

    results = run["results"]
    assert len(results) == 2
    error_results = [r for r in results if r["level"] == "error"]
    assert len(error_results) == 1
    err = error_results[0]
    assert err["ruleId"] == "spec_content_changed"
    assert err["message"]["text"] == report.findings[0].message
    assert err["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == "specs/ledger.rt"


def test_write_sarif_report_round_trip(tmp_path: Path) -> None:
    report = Report()
    report.add(
        Finding(
            severity="info",
            code="ensures_diff_skipped",
            message="Could not load baseline commit version for ensures comparison.",
            path=None,
        )
    )
    dest = tmp_path / "report.sarif"
    write_sarif_report(report, dest)
    loaded = json.loads(dest.read_text(encoding="utf-8"))
    assert loaded["runs"][0]["results"][0]["ruleId"] == "ensures_diff_skipped"
    assert "locations" not in loaded["runs"][0]["results"][0]


def test_witness_report_schema_validates_example() -> None:
    import jsonschema

    schema = json.loads(WITNESS_SCHEMA.read_text(encoding="utf-8"))
    instance = {
        "version": 1,
        "created_at": "2026-01-01T00:00:00+00:00",
        "verdict": "fail",
        "findings": [
            {
                "severity": "error",
                "code": "missing_baseline",
                "message": "No baseline manifest",
                "path": ".sistrum/baseline.json",
            }
        ],
    }
    jsonschema.validate(instance=instance, schema=schema)
