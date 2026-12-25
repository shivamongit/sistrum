import argparse
import json
from pathlib import Path

import jsonschema
import pytest

from sistrum.check import Report, apply_strength, check_against_baseline, write_report
from sistrum.cli import cmd_check
from sistrum.strength.backends import (
    NullStrengthBackend,
    StubMutationBackend,
    load_stub_fixture_map,
    resolve_strength_backend,
)

ROOT = Path(__file__).resolve().parent.parent
WITNESS_SCHEMA = ROOT / "schema" / "witness-report.schema.json"
LEDGER_FIXTURE = ROOT / "fixtures" / "strength_stub" / "ledger.json"


def test_null_backend_returns_no_kill_rate() -> None:
    backend = NullStrengthBackend()
    result = backend.measure(Path("/tmp"), ("specs/ledger.rt",))
    assert result.backend == "none"
    assert result.kill_rate is None
    assert result.notes


def test_stub_backend_averages_fixture_paths() -> None:
    backend = StubMutationBackend(
        {"specs/a.rt": 1.0, "specs/b.rt": 0.5},
        notes="unit test",
    )
    result = backend.measure(ROOT, ("specs/a.rt", "specs/b.rt", "specs/c.rt"))
    assert result.backend == "stub"
    assert result.kill_rate == 0.75
    assert result.notes == "unit test"


def test_stub_backend_rejects_out_of_range_rates() -> None:
    with pytest.raises(ValueError, match="\\[0, 1\\]"):
        StubMutationBackend({"specs/x.rt": 1.1})


def test_load_stub_fixture_map_from_file() -> None:
    mapping = load_stub_fixture_map(LEDGER_FIXTURE)
    assert mapping == {"specs/ledger.rt": 0.75}


def test_report_json_includes_strength_when_applied(witness_repo: Path) -> None:
    backend = StubMutationBackend(load_stub_fixture_map(LEDGER_FIXTURE))
    report = check_against_baseline(witness_repo, witness_repo / ".sistrum" / "baseline.json")
    apply_strength(report, backend, witness_repo, witness_repo / ".sistrum" / "baseline.json")
    assert report.strength is not None
    assert report.strength.kill_rate == 0.75

    out = witness_repo / "report-strength.json"
    write_report(report, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    schema = json.loads(WITNESS_SCHEMA.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)
    assert data["strength"]["backend"] == "stub"
    assert data["strength"]["kill_rate"] == 0.75


def test_check_cli_strength_stub(witness_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(witness_repo)
    fixture = witness_repo / "strength-fixture.json"
    fixture.write_text(
        json.dumps({"specs/ledger.rt": 0.25}),
        encoding="utf-8",
    )
    args = argparse.Namespace(
        baseline=None,
        report=None,
        json=True,
        format="json",
        no_static=True,
        warn_as_error=False,
        strength=True,
        strength_backend="stub",
        strength_stub_fixture=str(fixture),
    )
    assert cmd_check(args) == 0
    report_json = witness_repo / ".sistrum" / "report.json"
    data = json.loads(report_json.read_text(encoding="utf-8"))
    assert data["strength"]["kill_rate"] == 0.25


def test_resolve_strength_backend_none_and_stub() -> None:
    assert isinstance(resolve_strength_backend("none"), NullStrengthBackend)
    stub = resolve_strength_backend("stub", stub_fixture_path=LEDGER_FIXTURE)
    result = stub.measure(ROOT, ("specs/ledger.rt",))
    assert result.kill_rate == 0.75


def test_report_without_strength_omits_field() -> None:
    report = Report()
    assert "strength" not in report.to_dict()
