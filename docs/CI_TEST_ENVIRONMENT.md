# CI test environment — VLESS Gateway

Scope: CI/development only. Integration and UI remain 1.0.0-beta003.
The declared validated environment is in `ci_test_environment.json`; direct package
pins must match `requirements.test.txt`. The current matrix has one Python 3.14 cell,
Ubuntu 24.04, HA 2026.10.0, legacy fixture 0.13.371, frontend 20260930.2 and
habluetooth 9.0.0. The GitHub CI baseline is run 50868658698 (job 157009416842)
at 9c3079c8b6ca1a15b8cb8faf66fbfe1537576163, Python 3.14.10.
HACS does not declare a minimum HA version; minimum-version coverage is not verified.
No additional minimum environment is claimed or silently removed.

The existing habluetooth pin protects the legacy fixture's recover_adapter import
against the known 10.x incompatibility. See Hikvision PR #29 (CI 52327337586)
and accepted PR #30. No issue was demonstrated with josepy in this 3.14 cell;
the successful baseline resolved josepy 2.4.0 / acme 5.7.0. They remain
transitive, not new runtime or test pins.

Python package version updates are not currently enabled in Dependabot (Actions
updates remain enabled). Do not introduce a global restriction. If enabling a
pip/uv ecosystem, first review exact scope, fixture compatibility boundaries
and security alerts; never disable alerts or security updates to mask an issue.
Review the temporary compatibility constraint on each migration or relevant alert.

The workflow creates an isolated venv, checks source policy before installation, runs pip check after
the final install, tests effective versions and real fixture imports, and uploads
a runner/package evidence report with the checked-out SHA and final pytest JUnit report (including skip details). The artifact records pip freeze and pip inspect,
not configuration or device data. It is an observed graph, not a fully locked or
hash-verified environment; a reproducibility/constraints migration is separate.
Existing full unittest and real-HA pytest scenarios, browser tests, Hassfest,
HACS and validate remain required.

A later isolated candidate may replace the legacy fixture with official
pytest-homeassistant matching the target HA Core, after upstream metadata,
frontend constraints, fixture compatibility and full CI are checked. Do not
install overlapping fixture packages together. Preserve the proven environment
until the migration has passed. No operational HA or gateway changes are implied.
