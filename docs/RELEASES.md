# Update and publication policy

## Source of truth

- `main` is the canonical source branch.
- This repository does not publish GitHub Releases or attach generated archives through the Releases API.
- Reviewed pull requests and committed source are the delivery record.
- Automatic release tags are not used; an integration version does not by itself require a Git tag.

## Version lineage

Integration and UI versions use `X.Y.Z` for stable versions and `X.Y.Z-betaNNN` for betas. The current candidate is `1.0.0-beta002` for both identities.

The installed integration manifest provides the second value in the displayed `UI vX.Y.Z / A.B.C` line. The first value follows the panel metadata, bundled UI and cache key. Both values retain their full beta suffixes.

## Publication gate

Before an accepted update is merged into `main`:

1. Repository checks are green.
2. Functional tests for the affected integration behavior are complete.
3. `CHANGELOG.md` is updated and the owner has confirmed a beta merge.
4. No gateway credentials, private keys, tokens or private diagnostics are present in tracked files or generated assets.
5. The accepted implementation remains traceable to the reviewed pull request and merged commit; no GitHub Release or automatic release tag is created.
