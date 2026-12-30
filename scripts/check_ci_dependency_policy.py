"""Check the declared and effective VLESS Gateway CI environment (stdlib only)."""
from __future__ import annotations

import argparse
from importlib import metadata
import json
from pathlib import Path
import platform
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
DECLARATION = ROOT / "docs/ci_test_environment.json"
REQUIREMENTS = ROOT / "requirements.test.txt"
WORKFLOW = ROOT / ".github/workflows/repository-checks.yml"
DEPENDABOT = ROOT / ".github/dependabot.yml"
LEGACY = "pytest-homeassistant-custom-component"
REPLACEMENT = "pytest-homeassistant"
REQUIRED = {"homeassistant", LEGACY, "home-assistant-frontend", "habluetooth"}


def load_declaration():
    return json.loads(DECLARATION.read_text(encoding="utf-8"))


def validate_policy(data, requirements, workflow, dependabot):
    packages = data["packages"]
    if data["schema_version"] != 1 or set(packages) != REQUIRED:
        raise ValueError("Missing or unexpected CI environment package declaration")
    if data["python"] != "3.14" or data["runner"] != "ubuntu-24.04":
        raise ValueError("Review Python/runner migration separately")
    if any(not isinstance(value, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", value)
           for value in packages.values()):
        raise ValueError("CI environment versions must be exact numeric versions")
    boundary = data["constraints"]["habluetooth"]
    if boundary["marker"] != 'python_version >= "3.14"' or boundary["incompatible_major_at_least"] != 10:
        raise ValueError("Review the Bluetooth fixture compatibility boundary explicitly")
    if int(packages["habluetooth"].split(".")[0]) >= boundary["incompatible_major_at_least"]:
        raise ValueError("habluetooth 10.x or newer is incompatible with the current fixture")
    expected = [
        f"{name}=={version}" + (
            f"; {boundary['marker']}" if name == "habluetooth" else ""
        )
        for name, version in packages.items()
    ]
    declared = [line.strip() for line in requirements.splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
    if sorted(declared) != sorted(expected):
        raise ValueError("Requirements differ from the reviewed CI environment declaration")
    if 'python-version: "3.14"' not in workflow or "runs-on: ubuntu-24.04" not in workflow:
        raise ValueError("Workflow Python/runner differs from the declared environment")
    if re.search(r"(?m)^\s*-\s*package-ecosystem\s*:\s*['\"]?(pip|uv)\b", dependabot):
        raise ValueError("Review scoped Python Dependabot rules before enabling pip/uv updates")


def validate_installed(data, python_version, get_version=metadata.version):
    if python_version != data["python"]:
        raise ValueError(f"Unexpected Python {python_version}; expected {data['python']}")
    for name, expected in data["packages"].items():
        actual = get_version(name)
        if actual != expected:
            raise ValueError(f"{name}: installed {actual}, expected {expected}")
    try:
        get_version(REPLACEMENT)
    except metadata.PackageNotFoundError:
        pass
    else:
        raise ValueError("Do not load both Home Assistant pytest fixture frameworks")


def actual_smoke():
    from habluetooth.util import recover_adapter
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    if not callable(recover_adapter) or not callable(HomeAssistant) or not callable(MockConfigEntry):
        raise ValueError("HA fixture or Bluetooth API is not callable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", action="store_true", help="Check installed packages and real imports")
    args = parser.parse_args()
    declaration = load_declaration()
    validate_policy(declaration, REQUIREMENTS.read_text(encoding="utf-8"),
                    WORKFLOW.read_text(encoding="utf-8"), DEPENDABOT.read_text(encoding="utf-8"))
    if args.runtime:
        validate_installed(declaration, ".".join(map(str, sys.version_info[:2])))
        actual_smoke()
        print(f"Python {platform.python_version()}, {platform.platform()}")
        for package in declaration["packages"]:
            print(f"{package}=={metadata.version(package)}")
        print("Installed versions and real fixture API checks passed.")
    else:
        print("Declared dependency policy passed; runtime is not verified by this check.")


if __name__ == "__main__":
    main()
