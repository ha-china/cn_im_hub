---
name: ha-review
description: Reviews code changes and PRs with a consistent HA-flavored methodology and output format — merge-base diff, provenance of values, state reset checks, severity-tagged findings. Use when the user asks to review a PR or changes in this repo.
---

# Review code changes

Adapted from home-assistant/core `.claude/skills/ha-review` (dev, fetched
2026-12-17; upstream © Home Assistant, Apache-2.0:
https://github.com/home-assistant/core/tree/dev/.claude/skills/ha-review).
Base-branch resolution and quality-scale step adjusted for this repo.

## Scope

Unless instructed otherwise, review the full changes (branch plus
uncommitted ones) against the target branch. Resolve the base to an
available ref (prefer `origin/main`, then a local `main`) and review:

```sh
git diff "$(git merge-base "$BASE_REF" HEAD)"
```

Default base: `main`.

## Analyze the changes for

- Code quality and style consistency
- Potential bugs or issues
- Performance implications
- Security concerns (path handling / allowlist expansion, credentials in
  logs, injection surfaces, unvalidated input reaching APIs)
- Test coverage
- Documentation updates if needed (README, CONFIG.zh-CN.md,
  services.yaml descriptions, translations)
- Values that reach new code from existing code — read the producing side,
  including its fallbacks and defaults, not only the diff
- State added to an entity or runtime — check where it is reset (reconnect,
  reload, subentry removal)

## Quality scale

This repo does not carry `quality_scale.yaml`; skip that step unless the
change explicitly claims quality-scale compliance — then verify with the
`ha-quality-scale-verify` skill.

## Verification

- After the review, double-check each finding (parallel subagents where
  available, max 10 at a time).
- When a finding suggests a change, also check the suggested change is
  valid (e.g. does not violate HA's pylint plugin rules, matches HA 2026.12
  APIs).
- Gather results and summarize them in the final review.

## IMPORTANT

- Just review. DO NOT make any changes.
- Be constructive and specific.
- No need to run tests or linters — review the changes. (CI already runs
  hassfest, HACS validation, and the unittest regression suite.)
- No need to highlight things that are already good.

## Output format

List specific comments per file/line, then an overall assessment with a
bullet list:

```
Overall assessment: request changes.
1. [CRITICAL] client.py:143 - Memory leak
2. [PROBLEM] service.py:87 - Inefficient algorithm
3. [SUGGESTION] test_send.py:45 - Improve x variable name
4. [NIT][PRE-EXISTING] const.py:12 - Unused constant
```

- Include file and line numbers where possible.
- Flag findings with `[PRE-EXISTING]` after the category when the issue
  already exists on the base branch and the change only touches, moves, or
  sits next to it. Confirm against the base branch before flagging;
  pre-existing findings alone must not make the assessment "request changes".
