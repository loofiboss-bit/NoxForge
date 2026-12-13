# NoxForge 22.0.0 candidate qualification

Version: 22.0.0

Release state: development-candidate

Release lifecycle baseline: v21.0.6 (`13f38f661998f5b0a94a3ccf841eca29ce0780f5`)

## Status

Phase 0 initialized (`VERSION = 22.0.0`, Tokens Schema 18, `docs/NOXFORGE_V22_PLAN.md`, and `distribution/release-manifest.json` updated). Full automated gate evidence will be recorded after Phase 6 completion.

## Remaining limitations

Offscreen tests, container checks, and isolated virtual Wayland sessions do not substitute for physical qualification. Physical login/PAM, physical pointer/cursor, audio/power, mixed-display checks, full live motion matrix, live host Arch upgrade/rollback, and experimental biometric face authentication remain `pending`.
