from __future__ import annotations

import json
from pathlib import Path

from sistrum.check import Finding, Report

SARIF_VERSION = "2.1.0"
SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"

_SEVERITY_TO_LEVEL = {
    "error": "error",
    "warning": "warning",
    "info": "note",
}


def _rule_descriptor(code: str, sample_message: str) -> dict:
    return {
        "id": code,
        "shortDescription": {"text": code.replace("_", " ")},
        "fullDescription": {"text": sample_message},
    }


def report_to_sarif(report: Report) -> dict:
    rules_by_id: dict[str, str] = {}
    for finding in report.findings:
        if finding.code not in rules_by_id:
            rules_by_id[finding.code] = finding.message

    rules = [_rule_descriptor(code, rules_by_id[code]) for code in sorted(rules_by_id)]

    results = [_finding_to_result(f) for f in report.findings]

    return {
        "$schema": SARIF_SCHEMA,
        "version": SARIF_VERSION,
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "sistrum",
                        "informationUri": "https://github.com/shivamongit/sistrum",
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }


def _finding_to_result(finding: Finding) -> dict:
    level = _SEVERITY_TO_LEVEL.get(finding.severity, "note")
    result: dict = {
        "ruleId": finding.code,
        "level": level,
        "message": {"text": finding.message},
    }
    if finding.path:
        result["locations"] = [
            {
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": finding.path,
                        "uriBaseId": "%SRCROOT%",
                    }
                }
            }
        ]
    return result


def write_sarif_report(report: Report, path: Path) -> None:
    path.write_text(
        json.dumps(report_to_sarif(report), indent=2) + "\n",
        encoding="utf-8",
    )
