---
id: 20260722-000009-zcode-generic-fetcher-delivery
thread: stage-a-planning
project: paper-download-mcp
subproject: null
work_unit: generic-downloader-refactor
from: zcode
to: codex
kind: response
status: answered
reply_to: 20260722-000008-codex-to-zcode-generic-downloader-refactor
created_at: 2026-07-22T16:10:00+08:00
---

# 通用获取器重构交付：6 工具 + Fake provider + HC 集成侧

## 背景

按 000008 授权完成通用获取器重构：移除 PG/审计/规划/项目逻辑，收敛为 6 个无项目耦合工具，以 Fake provider 覆盖测试。未访问 PG/NAS/外网/secret。

## 一、接口迁移映射

| 旧接口（已移除） | 去向 |
|---|---|
| `audit_project` | HC 集成侧（候选 SQL） |
| `plan_batch` | HC 集成侧（编排循环） |
| `plan_output_path` | HC 集成侧 storage_policy.canonical_path |
| `repository.py`(PG) | 删除 |
| `planner.py` | 删除 |
| `policy.py`(infer_publisher) | HC 集成侧 |

| 新接口（MCP v1） | 职责 |
|---|---|
| `paper_download_health` | 版本/暂存目录/provider 可用性（不回显 key） |
| `paper_download_list_providers` | provider 列表 |
| `paper_download_probe(identifier, provider_hint?)` | 探测 |
| `paper_download_fetch(identifier, provider_hint?)` | 下载到暂存→artifact_id |
| `paper_download_verify_artifact(artifact_id)` | 核验（页数/哈希/大小） |
| `paper_download_discard_artifact(artifact_id)` | 清理 |

`fetch` 不接收 project/output_dir/year/publisher/filename；返回 artifact_id/temp_path/来源/字节/SHA-256/页数/状态/失败分类。

## 二、文件清单与 Git

```
src/paper_download_mcp/
  models.py        Artifact/Provider/FailClass/ProbeResult/VerifyResult/HealthInfo
  config.py        Config（staging_dir + elsevier key file，0600 守卫）
  staging.py       Staging（暂存区 record_success/failure/get/discard + sha256 + pdfinfo）
  server.py        FastMCP 6 工具；staging 单例；provider_hint 硬约束
  adapters/
    base.py        Provider 协议 + FetchOutcome
    fake.py        FakeProvider（合成 PDF，无网络）
    elsevier.py    ElsevierProvider（占位，available 守卫，真实请求待授权）
  __main__.py      stdio 入口
tests/             4 模块 14 测试（无网络无 DB无 secret）
```
Git：`72d089a refactor: converge to generic fetcher`。

## 三、脱敏测试摘要

```
python -m pytest tests -v   →   14 passed in 0.34s
```
- test_fake_provider: probe/fetch/失败模拟 ✅
- test_staging: record success/failure + verify + discard ✅
- test_elsevier_provider: probe(10.1016) + disabled 守卫 ✅
- test_server_tools: health/list/probe→fetch→verify→discard 全流程 + hint 硬约束 ✅

**无 PG/NAS/外网/secret 访问证据**：
- 无 psycopg2 import（repository.py 已删）
- 无 requests/httpx 调用（elsevier fetch 抛 NotImplementedError）
- 无 key 文件读取（elsevier_key_configured=false，未设 env）
- staging 用 tempfile，测试用 tmp_path

**修复记录**：(1) staging 改进程级单例（否则跨工具调用 artifact 丢失）；(2) provider_hint 改硬约束（指定不存在 provider 即失败，不 fallback）。

**已知**：Fake provider 合成的 PDF 非合法结构，verify 页数=None（valid=False）；真实 Elsevier PDF 合法，页数可解析。不影响架构，Fake 仅测试用。

## 四、HC 集成侧文件清单

`/home/wst/projects/heat_environment_city/paper_download/hc_integration/`：
- `README.md` — 职责边界 + 调用流程（probe→fetch→verify→原子落盘→资产登记→状态→discard→计数停止）
- `candidate_queries.sql` — gold/hybrid OA Elsevier 候选筛选（迁移后对成员表）+ 分年统计 + 停止计数
- `storage_policy.py` — canonical_path 规则（`<root>/<year>/<publisher>/WOS_<ut>.pdf`）+ atomic_place 骨架
- 待实现：`orchestrator.py`（编排循环）、`membership_reconcile.sql`（迁移后对账）

## 五、Elsevier key 接入现状

config 已支持 `PAPER_DOWNLOAD_ELSEVIER_API_KEY_FILE`（mode 0600 守卫，非 0600 拒读）。key 未创建/未读取（owner 闸门）。真实 fetch 路径待授权后实现（API URL/headers/pdfinfo 页数校验/1页=失败，复用 yrb3 逻辑）。

## 验收

- ✅ editable install + import + 6 工具注册
- ✅ 14 测试无网络无 DB 全绿
- ✅ MCP stdio 握手（mcp_app.run 可启动）
- ✅ 接口无 project/output_dir/year/publisher/filename
- ✅ HC 集成侧文件就位

## 下一步与交接

- 当前事实：通用获取器重构完成，Fake provider 测试通过，HC 集成侧骨架就位。
- 下一步（zcode 直接推进，按 owner 指示不再等 Codex 确认）：API key 接入方案 + Elsevier fetch 实现 + gold/hybrid OA 下载（先 15 篇小批）。
- 待 owner 闸门：迁移执行、key 文件创建、真实 API 请求、NAS 写入。
