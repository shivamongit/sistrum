from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class StrengthResult:
    backend: str
    kill_rate: float | None = None
    notes: str | None = None

    def to_dict(self) -> dict:
        out = {"backend": self.backend}
        if self.kill_rate is not None:
            out["kill_rate"] = self.kill_rate
        if self.notes:
            out["notes"] = self.notes
        return out


@runtime_checkable
class StrengthBackend(Protocol):
    def measure(self, root: Path, spec_paths: tuple[str, ...]) -> StrengthResult:
        """Run strength measurement for pinned specification paths."""
        ...


class NullStrengthBackend:
    """Placeholder backend that does not run external mutation tooling."""

    def measure(self, root: Path, spec_paths: tuple[str, ...]) -> StrengthResult:
        del root, spec_paths
        return StrengthResult(
            backend="none",
            kill_rate=None,
            notes="No strength backend configured; mutation scoring was not run.",
        )


class StubMutationBackend:
    """Test double: returns configured kill rates per repository-relative spec path."""

    def __init__(
        self,
        path_kill_rates: dict[str, float],
        *,
        notes: str | None = None,
    ) -> None:
        for path, rate in path_kill_rates.items():
            if not 0.0 <= rate <= 1.0:
                msg = f"kill_rate for {path!r} must be in [0, 1], got {rate}"
                raise ValueError(msg)
        self._path_kill_rates = dict(path_kill_rates)
        self._notes = notes

    def measure(self, root: Path, spec_paths: tuple[str, ...]) -> StrengthResult:
        del root
        rates: list[float] = []
        for rel in spec_paths:
            if rel in self._path_kill_rates:
                rates.append(self._path_kill_rates[rel])
        if not rates:
            return StrengthResult(
                backend="stub",
                kill_rate=None,
                notes=self._notes
                or "Stub backend: no fixture kill_rate for the pinned spec paths.",
            )
        kill_rate = sum(rates) / len(rates)
        return StrengthResult(
            backend="stub",
            kill_rate=kill_rate,
            notes=self._notes,
        )


def load_stub_fixture_map(path: Path) -> dict[str, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("stub fixture JSON must be an object mapping paths to kill_rate")
    out: dict[str, float] = {}
    for key, value in data.items():
        if not isinstance(key, str):
            raise TypeError("stub fixture keys must be path strings")
        rate = float(value)
        if not 0.0 <= rate <= 1.0:
            raise ValueError(f"kill_rate for {key!r} must be in [0, 1], got {rate}")
        out[key.replace("\\", "/")] = rate
    return out


def resolve_strength_backend(
    name: str | None,
    *,
    stub_fixture_path: Path | None = None,
) -> StrengthBackend:
    backend = (name or "none").lower()
    if backend == "none":
        return NullStrengthBackend()
    if backend == "stub":
        if stub_fixture_path is not None and stub_fixture_path.is_file():
            mapping = load_stub_fixture_map(stub_fixture_path)
            return StubMutationBackend(
                mapping,
                notes=f"Stub fixture: {stub_fixture_path}",
            )
        return StubMutationBackend({}, notes="Stub backend with no fixture file.")
    raise ValueError(f"unknown strength backend: {name!r} (expected none or stub)")

