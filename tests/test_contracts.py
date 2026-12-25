from sistrum.contracts import scan_source


def test_vacuous_detected():
    text = "pub fn f() -> bool\n    ensures { result.now ≡ result.now }\n{ true }\n"
    scan = scan_source("vacuous_ensures.rt", text)
    assert any("vacuous" in f or "tautology" in f for f in scan.flags)


def test_proof_escape_detected():
    text = "lemma bad := unproved\n"
    scan = scan_source("bad.antt", text)
    assert any(f.startswith("proof_escape") for f in scan.flags)


def test_ensures_extraction():
    from sistrum.contracts import extract_ensures_blocks

    text = "ensures { a == 1 } ensures { b == 2 }"
    blocks = extract_ensures_blocks(text)
    assert len(blocks) == 2
