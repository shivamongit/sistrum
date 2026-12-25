"""Backward-compatible re-exports of static contract scans."""

from sistrum.scans.static import (
    ENSURES_RE,
    FORBIDDEN_PROOF_ESCAPES,
    REQUIRES_RE,
    VACUOUS_ENSURES,
    ContractScan,
    extract_ensures_blocks,
    scan_source,
)

__all__ = [
    "ENSURES_RE",
    "FORBIDDEN_PROOF_ESCAPES",
    "REQUIRES_RE",
    "VACUOUS_ENSURES",
    "ContractScan",
    "extract_ensures_blocks",
    "scan_source",
]
