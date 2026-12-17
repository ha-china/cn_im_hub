---
name: ha-quality-scale-verify
description: Verifies whether an integration follows a specific HA integration quality scale rule or tier (Bronze/Silver/Gold/Platinum) by fetching the official rule doc and proving it with tools or code reading. Use when asked to check a rule (e.g. "check cn_im_hub against the config-flow rule") or a tier.
---

# Verify quality scale rule

Adapted from home-assistant/core `.claude/skills/ha-quality-scale-verify`
(dev, fetched 2026-12-17; upstream © Home Assistant, Apache-2.0:
https://github.com/home-assistant/core/tree/dev/.claude/skills/ha-quality-scale-verify).
Core-monorepo paths and validators adjusted for a custom integration repo.

Verify one rule at a time; for a full tier, verify each rule of that tier
(parallel subagents when possible).

Reading the code is not enough. Many rules have an objective threshold or a
validator — run the tool and read its result instead of inferring from the
source. Report the measured number or the tool's verdict; when a rule is a
judgment from reading code, say so; when you could not check it, mark it
**unverified** rather than implying a pass.

## 1. Understand the rule

Fetch the rule doc from
`https://raw.githubusercontent.com/home-assistant/developers.home-assistant/refs/heads/master/docs/core/integration-quality-scale/rules/{rule_name}.md`
and read the exact requirement — the wording matters (e.g. test-coverage is
"Above 95% test coverage for all integration modules": per module, strictly
above 95%). Note the tier, required patterns, and exemption criteria.

## 2. Inspect the integration (this repo)

Code: `custom_components/cn_im_hub/` (local working tree or a checked-out
PR head, not the base branch). Tests: `tests/`.

**Repo differences from core:**
- No `quality_scale` key in `manifest.json` and no `quality_scale.yaml` —
  custom integrations do not declare tiers. If a tier is claimed anyway,
  verify from Bronze up, from scratch. Default usage: verify the specific
  rules requested as best-practice checks.
- Docs for this integration are `README.md` and `CONFIG.zh-CN.md` in the
  repo root (there is no home-assistant.io page); rule sections about docs
  check these files.
- Library versions: match `requirements` from `manifest.json`
  (https://pypi.org/pypi/<package>/json for the latest).

## 3. Which rules to verify

- **A single requested rule**: verify just that rule.
- **Code change only** (the usual PR case): map the diff to the rules it
  implicates and check those — the bar is no regression.
- **A tier claim**: verify every rule from Bronze up to the target tier,
  from scratch.

## 4. How to prove each rule

Run checks matching the versions the change pins; a missing or stale
dependency is a build-environment gap to fix, not a rule violation.

- **hassfest** — in CI via `.github/workflows/hassfest.yaml`
  (`home-assistant/actions/hassfest@master`); locally it needs a core
  checkout (`python -m script.hassfest --integration-path
  custom_components/cn_im_hub`). Validates `config-flow`, `runtime-data`,
  `test-before-setup`, `unique-config-entry`, `discovery`, and
  `reconfiguration-flow` wiring. Caveat: a rule's validator runs only when
  that rule is implemented; a clean run does not prove rules you did not
  check — verify those directly.
- **strict-typing (platinum)** — run mypy over `custom_components/cn_im_hub`
  directly (core's `.strict-typing` / `mypy_config` machinery does not
  exist here).
- **test-coverage (silver+)** — run coverage over
  `custom_components/cn_im_hub` with the existing test suite. The rule is
  strictly above 95% **per module**; report every module not above 95% with
  exact covered/total numbers and missing lines. Note: the current suite
  covers only provider/dispatch logic, so most modules will fail this rule —
  report that honestly rather than inferring.
- **config-flow-test-coverage (bronze)** — every supported flow tested
  through error recovery to its correct terminal result (`CREATE_ENTRY`,
  `ABORT` with the right reason, duplicate/second-entry rejection). Options
  and subentry flows count.
- **brands (bronze)** — brand images must exist in the integration's own
  `brand/` folder (the current mechanism, what custom integrations use;
  this repo ships `custom_components/cn_im_hub/brand/` with icon/logo,
  dark and @2x variants) **or** in the home-assistant/brands repo (legacy
  central mechanism for core-bundled integrations). Verify the local
  folder; submitting to the central brands repo is NOT required for
  custom integrations.
- **Everything else** — verify by reading the code against the rule doc.

Rules are cumulative and enforced at or above their own tier (e.g.
`test-coverage` is Silver — it does not fail a Bronze-level check).

## 5. Report findings

Report rules with issues and rules you could not check. For each issue: the
rule, the problem, the evidence (measured result / tool output / file
location), and the fix. For unchecked rules: mark unverified and say what
is needed. State which checks you ran. If everything checked passes and
nothing is left unverified, say so in one line.
