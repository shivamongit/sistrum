import pytest

from sistrum.cli import main


def test_cli_top_level_help_exits_zero() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


def test_cli_check_help_exits_zero() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["check", "--help"])
    assert exc.value.code == 0


def test_cli_baseline_record_help_exits_zero() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["baseline", "record", "--help"])
    assert exc.value.code == 0


def test_cli_baseline_diff_help_exits_zero() -> None:
    with pytest.raises(SystemExit) as exc:
        main(["baseline", "diff", "--help"])
    assert exc.value.code == 0


def test_cli_version_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "sistrum" in capsys.readouterr().out
