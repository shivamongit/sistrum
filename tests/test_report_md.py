from sistrum.check import Finding, Report
from sistrum.report_md import report_to_markdown


def test_markdown_contains_verdict():
    r = Report()
    r.add(Finding("error", "spec_content_changed", "bytes differ", "specs/a.rt"))
    md = report_to_markdown(r)
    assert "**Verdict:** `fail`" in md
    assert "spec_content_changed" in md
