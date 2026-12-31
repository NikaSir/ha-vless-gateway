"""Regression tests for the CI dependency policy, independent of HA installation."""
from copy import deepcopy
from importlib import metadata
import unittest

from scripts import check_ci_dependency_policy as policy
from scripts import check_ci_lock as lock


class CIDependencyPolicyTests(unittest.TestCase):
    def setUp(self):
        self.data = policy.load_declaration()
        self.req = policy.REQUIREMENTS.read_text(encoding="utf-8")
        self.workflow = policy.WORKFLOW.read_text(encoding="utf-8")
        self.dependabot = policy.DEPENDABOT.read_text(encoding="utf-8")

    def check(self, data=None, req=None, workflow=None, dependabot=None):
        policy.validate_policy(
            self.data if data is None else data,
            self.req if req is None else req,
            self.workflow if workflow is None else workflow,
            self.dependabot if dependabot is None else dependabot,
        )

    def versions(self, replacements=None):
        packages = dict(self.data["packages"])
        packages.update(replacements or {})

        def get(name):
            if name not in packages:
                raise metadata.PackageNotFoundError(name)
            return packages[name]
        return get

    def test_baseline_declarations_agree(self):
        self.check()

    def test_incompatible_bluetooth_rejected_even_when_declarations_agree(self):
        data = deepcopy(self.data)
        data["packages"]["habluetooth"] = "10.0.1"
        with self.assertRaisesRegex(ValueError, "10.x"):
            self.check(data=data, req=self.req.replace("habluetooth==9.0.0", "habluetooth==10.0.1"))

    def test_fixture_unpinned_or_independently_changed_rejected(self):
        for version in (">=0.13.371", "==0.13.375"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                self.check(req=self.req.replace("==0.13.371", version))

    def test_frontend_or_ha_changed_independently_rejected(self):
        for old, new in (("20260930.2", "20261001.0"), ("2026.10.0", "2026.12.4")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.check(req=self.req.replace(old, new))

    def test_python_or_dependabot_change_rejected(self):
        with self.assertRaises(ValueError):
            self.check(workflow=self.workflow.replace('python-version: "3.14"', 'python-version: "3.13"'))
        with self.assertRaises(ValueError):
            self.check(dependabot=self.dependabot + "\n  - package-ecosystem: pip\n")

    def test_isolation_resolver_and_evidence_order(self):
        names = (
            "Create isolated test environment",
            "Install Home Assistant test runtime",
            "Capture resolved test environment",
            "Verify installed dependencies and HA fixture API",
            "Verify coordinator, config flow and real entity setup",
            "Retain test dependency evidence",
        )
        offsets = [self.workflow.index(f"      - name: {name}\n") for name in names]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn('python -m venv "$RUNNER_TEMP/nikas-ci-venv"', self.workflow)
        smoke = self.workflow[offsets[3]:].split("      - name:", 2)[1]
        self.assertIn("python -m pip check", smoke)
        self.assertNotIn("if:", smoke)
        self.assertIn("--junitxml=", self.workflow)
        self.assertIn('git", "rev-parse", "HEAD"', self.workflow)
        self.assertNotIn("continue-on-error:", self.workflow)

    def test_full_hash_lock_matches_declared_packages_and_install_order(self):
        full = lock.load_locks("3.14")
        for name, version in self.data["packages"].items():
            self.assertEqual(full[lock.normalize(name)][0], version)
        self.assertIn("--require-hashes --no-build-isolation", self.workflow)
        self.assertIn("-r requirements/ci/python-3.14.txt", self.workflow)
        self.assertIn("python scripts/check_ci_lock.py --python 3.14 --installed", self.workflow)
        self.assertNotIn("pip install -r requirements.test.txt", self.workflow)

    def test_installed_metadata_matches(self):
        policy.validate_installed(self.data, "3.14", self.versions())

    def test_effective_version_mismatch_and_dual_plugin_rejected(self):
        for changes in ({"habluetooth": "10.0.1"}, {"homeassistant": "2026.12.4"},
                        {"pytest-homeassistant": "2026.12.4"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                policy.validate_installed(self.data, "3.14", self.versions(changes))

    def test_wrong_python_and_missing_distribution_rejected(self):
        with self.assertRaises(ValueError):
            policy.validate_installed(self.data, "3.12", self.versions())

        def missing(name):
            raise metadata.PackageNotFoundError(name)
        with self.assertRaises(metadata.PackageNotFoundError):
            policy.validate_installed(self.data, "3.14", missing)


if __name__ == "__main__":
    unittest.main()
