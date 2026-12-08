# Specialized Panel Compliance Audit

**Audit target:** NikaS Specialized Panel UI Standard v2.2, Navigation Contract v1.3 and Shell v2.1

**Repository state:** installable VLESS Gateway panel scaffold

**Runtime version:** integration `1.0.0-beta003`, UI `1.0.0-beta003`

## Summary

The installable Home Assistant integration reads gateway API v1 through one coordinator. Overview, route and traffic values use only `panel.config.entity_roles`. Diagnostics additionally reads entries for the `vless_gateway` platform from Home Assistant's entity registry.

Automated contract checks can verify the implementation shape. Real iPhone portrait, cold-load, restart and Home Assistant Cloud acceptance remain required before runtime compliance is claimed.

## Compliance

| Requirement | Result | Evidence / remaining work |
|---|---|---|
| Standard documents synchronized | PASS | UI v2.2 and Navigation v1.3 match central revision `f2c934ab72795ccdeff12c0eac39658c36382d03`, verified by independent expected checksums. |
| Installable integration and HACS package | PASS | `custom_components/vless_gateway`, config flow, manifest, translations and `hacs.json` are present. |
| Specialized panel route | PASS | The integration registers `/dashboard-vless-gateway`, owned by `vless_gateway`. Its title opens `/home/overview`. |
| Panel lifecycle on initial gateway failure | PASS (automated) | Home Assistant tests cover early registration, failed initial polling, automatic recovery, ownership of an occupied route, and removal or disable during retry. The production browser test verifies empty telemetry remains explicit in the mounted panel. |
| Autonomous production bundle | PASS | One deterministic `vless-gateway-panel.js` is built from local sources; runtime imports and historical bundle chains are absent. |
| Canonical Shell v2.1 source | GAP | This integration currently pins an adapted local Shell copy. |
| Data truth and command safety | PASS | No fixed entity IDs are shipped. Missing, `unknown` and `unavailable` states are explicit. The UI contains no Home Assistant service calls. |
| Fixed shell and sole scroll owner | PASS | The vendored Shell v2.1 binds to `ha-panel`; Header and Bottom Tab Bar remain outside one viewport, and the capture-phase boundary guard prevents outer-page scrolling. |
| Scale and scroll contract | PASS | The gesture controller implements 75–200% focal pinch, 97–103% snap, stationary two-finger reset, native vertical scroll at 100% and bounded pan only above 100%. |
| Stable DOM / no polling or tab flicker | PASS | The shell mounts once. Visited tab subtrees are cached and hidden/inert; current-view values are reconciled without replacing fixed chrome. |
| Header geometry and identity | PASS | The shipped bundle displays both complete versions on one line. The UI version comes from the bundle and the integration version from Home Assistant's loaded manifest. The 52px plaque uses 22/700 title type (20px below 360px) and an 11–14px, 500-weight version line. Browser coverage includes 320px. |
| Native HA menu and title return | PASS | Left rail dispatches `hass-toggle-menu`. The centered title opens its declared parent and ignores ambient navigation hints. |
| Refresh feedback | PASS (automated) | The existing Header button awaits the read-only coordinator via Home Assistant WebSocket and changes to success/error for 1400 ms after a busy period of at least 900 ms. Production browser tests cover timing, duplicate activation, retry, render stability, reduced motion and disconnect. Phone acceptance is pending. |
| Bottom Tab Bar | PASS | Fixed full-width safe-area-aware four-tab bar with 26px MDI icons, 12/700 labels and primary active tint. |
| Optional common connection indicator | PASS | Explicitly disabled. It remains opt-in after real transport/freshness semantics are known. |
| Typography | PASS | Meaningful panel text stays within 12–25px. |
| Repository and packaged identity | PASS | The approved 512×512 alpha PNG is used in README and packaged at `custom_components/vless_gateway/brand/icon.png`. |
| Mandatory real-device acceptance | PENDING | Test on iPhone Pro Max portrait after the branch is installed in Home Assistant. |

## Scaffold content

- **Обзор:** factual Hero, intended LAN → Gateway → VLESS server → Internet topology and primary metrics.
- **Маршруты:** active route, routing mode, bypass state and network-contour placeholders.
- **Трафик:** receive/transmit rates, routed traffic, connection count and counters.
- **Диагн.:** integration identity plus raw state, timestamps and all attributes of involved entities.

## Acceptance still required

Before enabling the panel as operational, verify on the real phone:

1. cold load on LAN and Home Assistant Cloud/Nabu Casa;
2. full Home Assistant restart followed by repeated panel opens;
3. full version line and title return to the declared parent from each entry point;
4. fixed Header and Bottom Tab Bar during long Diagnostics scrolling and boundary pull;
5. focal pinch, bounded enlarged pan, 97–103% snap and stationary two-finger reset;
6. long-press `more-info` without accidental activation during pinch;
7. at least ten tab switches and repeated Home Assistant state updates without blank frames;
8. restart with the gateway offline, confirm the route and missing-data surface, restore the gateway, and observe recovery and Header refresh.
