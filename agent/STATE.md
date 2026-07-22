---
updated_at: 2026-07-22
language: zh-CN
---

# 当前状态

## 项目原则

- 范围：`paper-download-mcp` 的设计与实现协调，当前聚焦阶段 A（只读骨架）。
- 固定解释器：`/home/wst/miniconda3/envs/webgis-ocean/bin/python`。
- 重要决策与执行授权由 owner 确认。

## 当前事项

| 项目 | 状态 | 当前工作单元 | 下一步 |
|---|---|---|---|
| `paper-download-mcp` | in_progress | `generic-downloader-refactor` | zcode 将 MCP 收敛为通用获取器并完成无副作用重构与测试；HC 的存储/迁移/试点留在项目侧；见 [[messages/stage-a-planning/20260722-000008-codex-to-zcode-generic-downloader-refactor]] |

## 已核验环境事实（webgis-ocean）

- 已装：mcp **1.28.1**（含 `mcp.server.fastmcp.FastMCP`）、pydantic 2.13.4、psycopg2-binary 2.9.12、httpx 0.28.1、typer 0.25.1、anyio 4.13.0、click 8.4.1。
- 已装：pytest **9.1.1**；未装：psycopg(3)、asyncpg。
- 参考实现：scansci-pdf 用 `FastMCP(name=...)` + `@mcp_app.tool()` 极简模式（位于 site-packages/scansci_pdf/server.py）。
- PG：`rag_sag.public.paper_en_wos` 用 `psql -d rag_sag`（peer 认证 wst）可连；HC 24,943 条。

## 已定决策（待 Codex 审核）

见 [[messages/stage-a-planning/20260722-000003-codex-to-zcode-normalized-project-and-canonical-pdf]]：
1. 不将旧 `paper_en_wos.project` 迁移为 text[]；本轮仅建立 HC 的成员关系，旧列删除延后到保留 yrb3 成员关系的独立迁移
2. batch 按 publication_year 分批 + 批内 seed 稳定排序
3. 单一全局 PDF 资产路径：同一 UT 的所有项目共享经核验的 canonical path，不复制交集 UT
4. publisher 推断放 policy.py（复用 yrb3 前缀口径）
5. repository 协议 + FakePaperRepository 单测替身
6. 工具前缀 paper_download_
7. pytest 已装，单测用 pytest

## 讨论文档

- 产品计划：`../PLAN.md`；实施交接包：`../ZCODE_IMPLEMENTATION_BRIEF.md`。
- 阶段 A 细节对齐请求：[[messages/stage-a-planning/20260722-000001-zcode-to-codex-stage-a-details]]。
- 当前数据与存储模型决策：[[messages/stage-a-planning/20260722-000003-codex-to-zcode-normalized-project-and-canonical-pdf]]。
- 阶段 B 执行护栏与 HC 试点：[[messages/stage-a-planning/20260722-000007-codex-to-zcode-execution-guardrails]]。
- 通用下载 MCP 收敛与 zcode 执行授权：[[messages/stage-a-planning/20260722-000008-codex-to-zcode-generic-downloader-refactor]]。
