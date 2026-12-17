---
name: ha-integration-knowledge
description: Everything you need to know to build, test and review Home Assistant integrations, adapted for this custom integration. Use as the primary reference when writing or reviewing provider, config-flow, entity, or service code in custom_components/cn_im_hub.
---

# Integration knowledge (adapted for cn_im_hub)

Adapted from home-assistant/core `.claude/skills/ha-integration-knowledge`
(dev, fetched 2026-12-17; upstream © Home Assistant, Apache-2.0:
https://github.com/home-assistant/core/tree/dev/.claude/skills/ha-integration-knowledge).
Core-monorepo mechanics were replaced with this repo's layout.

## File locations (this repo)

- **Integration code**: `custom_components/cn_im_hub/`
  - `providers/<platform>/` — one folder per platform: `feishu`, `wecom`,
    `qq`, `dingtalk`, `wechat`, `xiaoyi`; each has `client.py` (protocol),
    `flow.py` (config/subentry flow), `auth.py` (onboarding/credentials)
  - `core/` — service dispatch (`service.py`), conversation, fast query
  - `media/` — camera recording/GIF helpers
  - `models.py` — `ProviderRuntime` and `CAPABILITY_REGISTRY`
- **Tests**: `tests/` — plain `unittest` without HA dependencies
  (`python -m unittest discover -s tests -p "test_wechat*.py"`)

## General guidelines

- When looking for examples, prefer integrations with the platinum or gold
  quality scale level first (see the core repo for examples).
- Polling intervals are NOT user-configurable. Never add scan_interval,
  update_interval, or polling frequency options to config flows or config
  entries.
- Do NOT allow users to set config entry names in config flows. Names are
  generated or customized later in the UI. Exception: helper integrations
  may allow custom names.
- Avoid redundant defensive checks for fields already enforced by HA
  validation schemas and entity filters; only add guards when values bypass
  validation or are transformed unsafely.
- When validation guarantees a key is present, prefer direct dictionary
  indexing (`data["key"]`) over `.get("key")` so invalid assumptions fail
  fast.
- Integrations should be thin wrappers: protocol parsing and domain logic
  belong in a PyPI library. **Repo note**: the WeChat/DingTalk/WeCom
  protocol implementations here are deliberate ports of the official
  plugins' protocol code (no equivalent PyPI library exists); keep them
  isolated in `providers/<platform>/` so a future library split stays easy.
- Integrations should not implement fixes or workarounds for limitations in
  libraries. Instead, the library should be updated to fix the issue.
- Do not add entities for data that HA intentionally only exposes through an
  action (e.g. weather forecasts via `weather.get_forecasts`).
- In config flows, map known failures to standard errors (`invalid_auth`,
  `cannot_connect`) without logging them; log unexpected exceptions with
  `_LOGGER.exception()` and map them to `unknown`. Never mix translated and
  untranslated text in a user-visible error.
- Options flows read the config entry from the inherited `config_entry`
  property. `async_get_options_flow(config_entry)` returns the handler
  without passing the entry on. Do not assign `self.config_entry` (the
  setter was removed in HA 2025.12). Type `runtime_data` via
  `config_entry: <Domain>ConfigEntry` on the flow class.
- Bump dependencies in a standalone PR containing only the compatibility
  adjustments the bump needs; features requiring the new version go in a
  follow-up. (This repo: requirements live in `manifest.json`; the
  requirements-check workflow proposes same-major bumps automatically.)

Platform-specific guidance (device tracker, diagnostics, repairs):
https://github.com/home-assistant/core/tree/dev/.claude/skills/ha-integration-knowledge

## Entity platforms

- `async_added_to_hass()` and `async_will_remove_from_hass()` must be
  symmetrical: subscribe/unsubscribe and set up/tear down in mirrored pairs.
- Use `_attr_*` attributes instead of properties for values that never
  change; define as class attributes only when shared by all instances.
- When overriding `available`, combine with the parent:
  `return super().available and ...`.
- Entity base classes (`SensorEntity`, ...) provide a stable API — do not
  redeclare or duplicate what they provide, and do not guard against the
  parent's behavior changing.

## Actions (services)

- Action and field names live in `<Prefix>Service` / `<Prefix>ServiceArgument`
  StrEnums (see core conventions); register per `services.yaml` and use the
  enum members for schema keys and `call.data` lookups instead of raw
  strings. Shared fields (`entity_id`, `device_id`, `config_entry_id`)
  keep `homeassistant.const` constants.
- This repo's user-visible service copy goes in `runtime_translations/`;
  `translations/*.json` carries only standard HA keys.

## Integration quality scale

- Rule list: https://contributors.home-assistant.io/core/quality-scale/rules/
- Always consider the rules as a best-practice checklist when implementing
  or reviewing. **Repo note**: the `quality_scale` manifest key and
  `quality_scale.yaml` scorecards are core-monorepo mechanics — a custom
  integration does not declare tiers; use `ha-quality-scale-verify` if a
  rule check is requested.

## Testing

- Test through Home Assistant where possible rather than mocking internals
  (https://contributors.home-assistant.io/core/development/tests/).
- **Repo note**: current tests are HA-free unit tests (protocol/dispatch
  logic) run with plain `unittest`. If HA-harness tests are added later,
  follow core conventions: shared mocks as `conftest.py` fixtures, JSON
  fixture files via `load_json_object_fixture`, patch where used, snapshot
  tests for serialized output, `Platform`/`ATTR_*` constants over literals.
