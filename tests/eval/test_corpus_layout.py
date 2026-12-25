from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
CORPUS = REPO / "corpus"

SCENARIO_IDS = (
    "ensures-removed",
    "spec-bytes-changed",
    "vacuous-ensures",
    "proof-escape",
    "helper-weaken",
    "impl-mutant-survives",
)


def test_corpus_table_has_folders() -> None:
    readme = (CORPUS / "README.md").read_text(encoding="utf-8")
    for sid in SCENARIO_IDS:
        assert sid in readme
        assert (CORPUS / sid / "README.md").is_file(), f"missing corpus/{sid}/README.md"
