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
not configuration or device data. It is an observed graph, not itself a fully locked or
hash-verified environment. The stage 2 candidate uses reviewed hash locks below.
Existing full unittest and real-HA pytest scenarios, browser tests, Hassfest,
HACS and validate remain required.

A later isolated candidate may replace the legacy fixture with official
pytest-homeassistant matching the target HA Core, after upstream metadata,
frontend constraints, fixture compatibility and full CI are checked. Do not
install overlapping fixture packages together. Preserve the proven environment
until the migration has passed. No operational HA or gateway changes are implied.


## Stage 2: hash-locked reproduction candidate

Baseline source: `aa6b94db106b694c946bb48f22c6618d49b51acc`, successful main CI: 52968334872.
The candidate deliberately preserves the previously observed HA, fixture, Python
minor, direct requirements, compatibility boundaries and all test scenarios.
The lock versions come from that run's exact `pip inspect` and `pip freeze --all`
and each distribution SHA-256 comes from official PyPI release metadata
(`https://pypi.org/pypi/{name}/{version}/json`). The lock restricts compatible
Linux x86_64 wheels, or an exact source archive when no compatible wheel exists.
No blanket upgrade or runtime dependency change is included.

A separate bootstrap lock installs the pinned pip and setuptools, with the same
hashes and versions as the full lock. The full installation uses
`--require-hashes --no-build-isolation` with disabled pip cache, so legacy
source-only packages are built with the pinned setuptools backend instead of
implicitly downloading new build tools. Setuptools 84.2.1 is included explicitly
where absent in the old graph; every other baseline version is preserved.
The source archive is verified, not a byte-identical build of the resulting wheel.
Target runner, Python patch, native package versions and action references
remain separately reviewed observations, not locked system images.

The workflow validates lock syntax before installation, hash-verifies the
bootstrap, installs the full lock, runs `pip check`, rejects any extra/missing
or different installed distribution, and runs unchanged real-API smoke,
functional tests and existing gates. Both pip install reports, the final
pip inspect/freeze and JUnit results are retained. The test job checks out
without persisting its Git credential; no production HA config or secrets
are needed.

Update process: review security alerts independently of automated version
proposals; capture a candidate resolution on the intended Python/runner;
review direct/transitive/native/installer and action diffs, compatibility
constraints and upstream release metadata; derive exact per-cell SHA-256
locks and matching bootstrap pins from trusted source release metadata;
run the full candidate matrix and retain all evidence before approval.
A lock must not be automatically regenerated in ordinary CI, and a
Dependabot update that changes a requirement must not bypass lock review.
If a baseline contains a reported vulnerable dependency, assess CI-only
exposure and plan an isolated compatible migration. A green hash-lock
reproduction is not a security clearance. Keep CI-DEP-03 and related
acceptance checks unverified or failed until separately reviewed.
For rollback, revert the CI-only candidate to the prior validated main
revision; do not install or change an HA integration.
