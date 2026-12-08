# Changelog

## 1.0.0-beta003

- Register the panel before the first gateway poll and retain it during Home Assistant's retry.
- Refresh telemetry through the read-only Home Assistant coordinator and show the request outcome in the Header.
- Verify startup recovery, route ownership and production refresh behavior in CI.

## 1.0.0-beta002

- Sync the pinned NikaS UI v2.2 and Navigation v1.3 documents.
- Show the complete bundled UI and installed integration versions on one title line, including on narrow phones.
- Update title typography, palette, and light and dark refresh colors.

## 1.0.0-beta001

- Added read-only gateway API v1, connection/reauth/reconfigure flow and 15-second coordinator.
- Added 19 factual HA roles mapped from registered sensor IDs; stale/unavailable values stay unavailable.
- Kept tokens in config entries and read-only controls disabled; gateway credentials never enter the panel.
- Displayed full UI/integration beta versions and retained the current shell/navigation.
- Added real Home Assistant coordinator, flow and entity setup tests; retained separate bench/phone acceptance.

All notable project changes are recorded here.

## [Unreleased]

## Integration 0.1.3 / UI 0.1.2 — 2026-09-13

- Main panel title now opens `/home/overview` regardless of opening source, query parameters, stored return routes, or referrer.
- Adopt Navigation Contract v1.3 and refresh the autonomous frontend cache version.

### Changed

- Migrate the panel to NikaS Specialized Panel UI Standard v2.2, Navigation Contract v1.2 and vendored host-bound Shell v2.1.
- Bump the integration to `0.1.2` and the panel UI to `0.1.1` with coherent cache busting.
- Replace viewport takeover sizing with the `ha-panel` boundary, canonical 60px Header, 64px Bottom Tab Bar and capture-phase iOS scroll-boundary guard.
- Keep all four views read-only, preserve explicit missing-data states and leave the optional connection indicator disabled.

- Bump the integration to `0.1.1`, prefix the Home Assistant/HACS name with `NikaS`
  and republish the approved local brand icon.
- Ship a standards-compliant 256×256 `icon.png` plus 512×512 `icon@2x.png`.
- Validate the approved 512×512 source against `icon@2x.png` and the 256×256 package separately.

### Added

- Installable panel-only `vless_gateway` custom integration version `0.1.0`.
- Autonomous VLESS Gateway UI `0.1.0` at `/dashboard-vless-gateway`.
- Read-only `Обзор`, `Маршруты`, `Трафик` and `Диагн.` views.
- Declarative entity-role boundary and registry-backed raw Diagnostics without guessed entity IDs.
- Deterministic frontend build and runtime/data-truth contract tests.
- Packaged approved gateway mark at `custom_components/vless_gateway/brand/icon.png`.

### Changed

- Promoted the repository from readiness-only bootstrap to an installable panel scaffold.
- Keeps all state-changing commands disabled until the gateway API and fail-closed write contract are verified.
- Keeps the optional common connection/freshness indicator disabled until explicitly requested for verified transport semantics.
