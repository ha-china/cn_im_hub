---
name: HA Custom Integration
description: Rules for maintaining this repo as a HACS/Marketplace custom integration — repository layout, hacs.json keys, manifest.json requirements, release and versioning rules, validation checks. Use when editing hacs.json, manifest.json, CI validation workflows, README, or publishing releases.
---

# HA custom integration (Marketplace / HACS)

Distilled from contributors.home-assistant.io (Marketplace area, checked 2026-12-17).
This repo is a **custom integration** distributed through HACS / the built-in
Marketplace (HA >= 2026.11). Full docs via the links at the bottom.

## Repository requirements (HACS action + catalog review check these)

- Public GitHub repo; `hacs.json` and `README.md` in root; GitHub repo
  description and topics set; Issues enabled.
- The integration lives in `custom_components/<domain>/` — the FIRST folder
  under `custom_components/` is what gets installed; one integration per repo.
- hassfest validation is **required by the catalog**:
  `.github/workflows/hassfest.yaml` → `home-assistant/actions/hassfest@master`.
- HACS action: `.github/workflows/validate.yaml` → `hacs/action@main` with
  `category: integration`.

## hacs.json keys

| Key | Type | Meaning |
|---|---|---|
| `name` | string | Display name users see |
| `content_in_root` | boolean | Content in repo root instead of `custom_components/<domain>/` |
| `zip_release` | boolean | Install from a ZIP asset attached to each release (integrations only) |
| `filename` | string | ZIP asset name (with `zip_release`) or file name |
| `homeassistant` | string | Min HA version for this release, e.g. `"2026.11.0"` (add `b0` to allow betas) |
| `persistent_directory` | string | Subfolder kept across updates (integrations only) |
| `hide_default_branch` | boolean | Don't offer default branch as installable version |
| `hacs` | string | Min HACS version (Marketplace reads but does not compare) |
| `country` | string/list | ISO 3166-1 alpha-2 codes for region-specific repos |

**This repo**: `content_in_root: false`, `zip_release: true`,
`filename: cn_im_hub.zip` → **every release MUST attach a `cn_im_hub.zip`
asset** (the Release workflow builds it from `custom_components/cn_im_hub/`).

## manifest.json essentials

- `domain`: only lowercase letters, digits, underscores, hyphens.
- `version`: **required** — the Marketplace refuses to install without it;
  must equal the release tag version.
- HACS additionally requires: `documentation`, `issue_tracker`,
  `codeowners`, `name`.
- `categories`: one to three known integration categories, no duplicates
  (missing = warning only, not a failure).
- `connectivity`: at least one known value (missing passes).
- `loggers`: real logger names — verify against the actual package source
  (e.g. lark-oapi logs under `"Lark"`, not `lark_oapi`); packages without
  logging calls must not be listed.
- `requirements`: pip specs installed by HA from the manifest; there is no
  requirements.txt.

## Releases and versioning

- The user-visible version is the tag of the latest **published** GitHub
  release. A tag without a release is not enough; no releases at all → users
  get the default-branch HEAD and see a commit hash as the version.
- manifest `version` must match the release tag.
- Propagation: release → HACS catalog data regenerates every 4 h →
  Marketplace reads it every 6 h; direct-link installs poll the GitHub API
  every 48 h. New releases can take hours to appear.
- Pre-releases are only offered to users who enable "Pre-release" for the
  repo, and only while newer than the latest stable release.
- Keep old releases published — users roll back by picking from releases.
  Deleting a release/tag: installed users keep their files; the Marketplace
  falls back to the default installable version.
- Gate a release to newer HA versions via `homeassistant` in `hacs.json`.

## HACS action checks (skippable via `ignore` for own runs; catalog accepts no ignores)

`archived`, `brands`, `description`, `hacsjson`, `images`, `information`,
`integration_categories`, `integration_connectivity`, `issues`, `topics`.
The `brands` check passes with a `brand/` folder inside the integration
(custom integrations do NOT need to submit to the home-assistant/brands
central repo — that is the legacy mechanism for core-bundled integrations).

## Marketplace install-time checks (hard failures)

- No `hacs.json` in root → cannot install or update.
- Files not in the documented places.
- Domain charset violations; domain already owned by another installed repo;
  replacing a built-in integration needs explicit user confirmation.
- Manifest not loadable after writing (wrong domain / missing version) →
  install is rolled back.
- Download or unpacked size > 100 MiB or > 50,000 files.

## README in the Marketplace

The README is shown on the repo page. Wrap GitHub-only sections (install
steps, badges) in `<!-- ha-marketplace:exclude-start -->` /
`<!-- ha-marketplace:exclude-end -->` to hide them there (HA >= 2026.12;
older versions ignore the markers). Markers inside code blocks are inert.

## References

- Validation: https://contributors.home-assistant.io/marketplace/reference/validation/
- Repository structure: https://contributors.home-assistant.io/marketplace/reference/repository-structure/
- hacs.json: https://contributors.home-assistant.io/marketplace/reference/hacs-json/
- Releases: https://contributors.home-assistant.io/marketplace/guides/releases/
- manifest field reference: https://developers.home-assistant.io/docs/creating_integration/manifest/
