---
name: cn-im-hub-project
description: cn_im_hub 仓库的工程约定与操作流程 — 架构地图、发版流程、测试命令、上游核查、依赖检查、CI 清单、协作约定。维护本仓库（改 providers、发版、核查上游、评审 PR、排查 CI）时使用。
---

# cn_im_hub 工程约定

6 平台国内 IM（飞书 / 企业微信 / QQ / 钉钉 / 微信 / 小艺）→ Home Assistant
的自定义集成。独立 Python，只移植适用于独立集成的上游改动；OpenClaw
宿主/插件 SDK 基础设施不移植。用户交流用中文。

## 架构地图

- `custom_components/cn_im_hub/providers/<platform>/` — 每平台三件套：
  `client.py`（协议实现）、`flow.py`（配置/子条目流）、`auth.py`（认证）
- `models.py` — `ProviderRuntime`（send_text / send_image / send_video /
  send_file / send_voice / send_media / send_tts / send_approval / send_card，
  均可选）+ `CAPABILITY_REGISTRY`：能力 = 字段非 None 自动推导
- `core/service.py` — `cn_im_hub.send_message` 入口；媒体统一走
  `send_media(target, media_bytes, media_type, target_type, file_name)`
- `media/camera.py` — 摄像头录像 / GIF / 快照；录像临时文件优先写
  `hass.config.media_dirs`（core 初始化时自动加入 allowlist，
  core_config.py），回退系统临时目录并显式加白名单
- `runtime_translations/` — 用户可见文案机制；**不要**把自定义文案放
  `translations/*.json` 顶层键（那里只放 HA 标准键）
- 所有平台 `allow_multiple=True`；runtime 按 `subentry_type:subentry_id` 键存储
- 微信 ilink 协议限制：仅近期有来消息的会话可推送，token 过期进入
  paused——预期行为，非 bug；`sendMessage ret=-2 prepare failed` =
  context_token 过期，同样预期

## 发版流程（版本号只在用户明确要求时改）

1. 改 `custom_components/cn_im_hub/manifest.json` 的 `version`
2. push main → `release-on-version-change.yml` 自动打 tag `vX.Y.Z` +
   双语 changelog + 附件 `cn_im_hub.zip`（hacs.json 要求 zip_release）
3. manifest version 必须与 tag 一致；无需求改 hacs.json 其他键时参考
   `ha-custom-integration` 技能

## 测试与验证

- `python -m unittest discover -s tests -p "test_wechat*.py"` — 37 项，
  无 HA 依赖（CI 的 regression/wechat-dispatch workflow 跑同样命令）
- `python -m compileall custom_components`
- 外部贡献 PR 不能自动跑 CI 时：查仓库 Settings → Actions →
  Fork pull request workflows 审批策略（文件层面无解）

## 上游核查（upstream.txt）

- 上游 = 各平台官方 OpenClaw 插件（npm 包），`upstream.txt` 是跟踪表
  （版本、核查日期、采纳/不采纳结论）
- 流程：npm registry dist-tags 对比基线 → 下载新版 tarball 与基线解包
  diff → 分类「宿主耦合（OpenClaw SDK，不移植）」vs「协议/可移植（对照
  移植）」→ 结论写回 upstream.txt 提交
- 本地解包基线放 `%TEMP%/opencode/up*`（会被清理，从 npm registry 重新下载）

## 依赖

- Dependabot 只管 github-actions（`.github/dependabot.yml`，周更）
- PyPI 依赖由 `requirements-check.yml` 每周一查：同主版本自动开 PR、
  跨主版本开 issue（脚本 `.github/scripts/check_requirements.py`）
- 依赖声明在 `manifest.json` 的 `requirements`（HA 机制），没有 requirements.txt

## CI 清单（.github/workflows/）

| 文件 | 作用 | 触发 |
|---|---|---|
| hassfest.yaml | HA 官方校验 | push/PR/每日定时 |
| validate.yaml | HACS 校验（hacs/action） | push/PR/手动 |
| wechat-dispatch.yaml | 微信回归（compileall + unittest） | push/PR（限路径） |
| requirements-check.yml | PyPI 依赖检查 | 每周一 cron |
| release-on-version-change.yml | 发版（tag + zip 资产） | manifest 变更 |
| issue-autoclose.yml | 报告者失联 2 个月自动关 issue | 每日 cron（手动默认 dry-run） |

脚本均在 `.github/scripts/`。

## 协作约定

- 结论必须依据实际源码（上游包 / HA core 源码），不凭感觉；核对 HA API
  用 master/对应版本 raw 源码
- PR 评审用 `ha-review` 技能；纯代码评审，必要时下载 PR head 本地跑测试
- 上游 PR 常见手法：zip_release 资产必须存在；hassfest/HACS 必须绿
