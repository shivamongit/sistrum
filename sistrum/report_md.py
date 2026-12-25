from __future__ import annotations

from sistrum.check import Report


def report_to_markdown(report: Report, *, title: str = "Sistrum witness report") -> str:
    lines = [f"## {title}", "", f"**Verdict:** `{report.verdict}`", ""]
    if not report.findings:
        lines.append("_No findings._")
        return "\n".join(lines) + "\n"

    by_sev: dict[str, list] = {"error": [], "warning": [], "info": []}
    for f in report.findings:
        bucket = by_sev.get(f.severity, by_sev["info"])
        bucket.append(f)

    for sev in ("error", "warning", "info"):
        items = by_sev[sev]
        if not items:
            continue
        lines.append(f"### {sev.title()}s ({len(items)})")
        lines.append("")
        for f in items:
            path = f"`{f.path}`" if f.path else ""
            lines.append(f"- **{f.code}** {path}: {f.message}")
        lines.append("")

    lines.append(
        "_Sistrum checks specification artifacts against an approved baseline; "
        "it does not run the Rattle prover._"
    )
    return "\n".join(lines) + "\n"
