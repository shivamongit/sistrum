from __future__ import annotations

import re
from dataclasses import dataclass, field

# Lightweight scan of Rattle/AnTT surface syntax (not a full parser).
REQUIRES_RE = re.compile(r"\brequires\b", re.IGNORECASE)
ENSURES_RE = re.compile(r"\bensures\b", re.IGNORECASE)
# Common vacuous equalities agents use to weaken checks.
VACUOUS_ENSURES = [
    re.compile(r"ensures\s*\{[^}]*≡\s*result\.now[^}]*\}"),
    re.compile(r"ensures\s*\{[^}]*≡\s*result[^}]*≡\s*result[^}]*\}"),
    re.compile(r"ensures\s*\{[^}]*true[^}]*\}"),
]

FORBIDDEN_PROOF_ESCAPES = [
    re.compile(r"\b(proved\s*=\s*False|unproved|axiom|postulate|admit|sorry)\b"),
]


@dataclass
class ContractScan:
    path: str
    requires_count: int
    ensures_count: int
    flags: list[str] = field(default_factory=list)


def scan_source(path: str, text: str) -> ContractScan:
    flags: list[str] = []
    for pat in FORBIDDEN_PROOF_ESCAPES:
        if pat.search(text):
            flags.append(f"proof_escape:{pat.pattern}")

    for pat in VACUOUS_ENSURES:
        if pat.search(text):
            flags.append("vacuous_ensures_suspected")

    # Detect ensures { ... result ≡ result ... } style tautologies (simplified).
    for m in re.finditer(r"ensures\s*\{([^}]+)\}", text, re.DOTALL):
        body = m.group(1)
        if (
            re.search(r"≡\s*result", body)
            and body.count("≡") >= 2
            and (
                re.search(r"result\s*\.now\s*≡\s*result\s*\.now", body)
                or "≡result" in body.replace(" ", "")
            )
        ):
            flags.append("tautology_ensures_suspected")

    return ContractScan(
        path=path,
        requires_count=len(REQUIRES_RE.findall(text)),
        ensures_count=len(ENSURES_RE.findall(text)),
        flags=sorted(set(flags)),
    )


def extract_ensures_blocks(text: str) -> list[str]:
    return [
        m.group(0) for m in re.finditer(r"ensures\s*(?:\([^)]*\))?\s*\{[^}]*\}", text, re.DOTALL)
    ]
