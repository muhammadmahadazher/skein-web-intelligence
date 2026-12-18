import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
REACT_STACK = {"react", "react-dom", "react-server-dom-webpack", "@types/react", "@types/react-dom"}


def test_react_group_is_complete_and_disjoint() -> None:
    config = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text(encoding="utf-8"))
    npm = next(item for item in config["updates"] if item["package-ecosystem"] == "npm")
    groups = npm["groups"]
    assert set(groups["react-stack"]["patterns"]) == REACT_STACK
    assert "dependency-type" not in groups["react-stack"]
    assert set(groups["react-security"]["patterns"]) == REACT_STACK
    assert groups["react-security"]["applies-to"] == "security-updates"
    for name in ("web-runtime", "web-tooling"):
        assert set(groups[name]["exclude-patterns"]) >= REACT_STACK


def test_python_updates_use_uv_lockfile_support() -> None:
    config = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text(encoding="utf-8"))
    python = [item for item in config["updates"] if item["directory"] == "/services/control-plane"]
    assert len(python) == 1
    assert python[0]["package-ecosystem"] == "uv"
    assert (ROOT / "services/control-plane/uv.lock").is_file()
    groups = python[0]["groups"]
    assert "asyncpg-stubs" in groups["python-typing"]["patterns"]
    assert "asyncpg-stubs" in groups["python-dependencies"]["exclude-patterns"]
    assert "update-types" not in groups["python-typing"]


@pytest.mark.parametrize("kind", ["fixture", "test"])
def test_async_event_loops_are_explicitly_isolated(kind: str) -> None:
    project = tomllib.loads(
        (ROOT / "services/control-plane/pyproject.toml").read_text(encoding="utf-8")
    )
    settings = project["tool"]["pytest"]["ini_options"]
    assert settings[f"asyncio_default_{kind}_loop_scope"] == "function"


@pytest.mark.parametrize(
    ("lock_path", "name", "minimum"),
    [
        ("services/control-plane/uv.lock", "opentelemetry-api", (1, 45, 2)),
        ("services/fetcher/Cargo.lock", "url", (2, 5, 9)),
        ("services/fetcher/Cargo.lock", "rustix", (1, 1, 6)),
        ("services/fetcher/Cargo.lock", "quinn-udp", (0, 5, 16)),
        ("services/fetcher/Cargo.lock", "serde_json", (1, 0, 157)),
    ],
)
def test_locked_dependencies_preserve_security_fixes(
    lock_path: str, name: str, minimum: tuple[int, int, int]
) -> None:
    lock = tomllib.loads((ROOT / lock_path).read_text(encoding="utf-8"))
    versions = [package["version"] for package in lock["package"] if package["name"] == name]
    assert versions, f"Expected dependency {name} in {lock_path}"
    for raw in versions:
        # These advisories have numeric stable fixes; do not accept a prerelease.
        assert "-" not in raw
        version = tuple(int(part) for part in raw.split("+", 1)[0].split("."))
        assert version >= minimum, f"{name} {raw} predates its security fix"
        if name == "quinn-udp":
            assert version < (0, 6, 0) or version >= (0, 6, 3)
