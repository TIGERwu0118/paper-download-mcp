---
type: agent-project
id: paper-download-mcp
status: draft
owner: user
language: zh-CN
created_at: 2026-07-22
---

# 项目：paper-download-mcp

## 目标与边界

- 目标：实现独立、可发布的 Python MCP 项目，面向研究项目的论文下载编排：读取 PostgreSQL 元数据、生成可审计任务计划、协调合规下载路径与长时工作器、记录下载结果。
- 首个规模化场景：heat_environment（HC，PG 中 24,943 条 WoS 元数据）。
- 阶段 A 边界：只读骨架——Python 包/pyproject/README/配置样例/MCP server/单测；4+1 只读接口；用 webgis-ocean 解释器。
- 阶段 A 不做：PG DDL/DML、复制/移动 NAS PDF、发起下载、启用 WebVPN/Tor/代理/Sci-Hub、复用 YRB3 脚本直接执行 HC。

## 输入与依据

- 产品计划：`../PLAN.md`；实施交接包：`../ZCODE_IMPLEMENTATION_BRIEF.md`。
- 数据源：`rag_sag.public.paper_en_wos`（HC 24,943 条）。
- 上游准备协作：`/home/wst/projects/heat_environment_city/paper_download/agent`。
- YRB3 经验：`/home/wst/projects/yrb3/文献下载集群/英文文献下载`。
- 固定解释器：`/home/wst/miniconda3/envs/webgis-ocean/bin/python`。

## 角色与阶段验收

见 `../README.md` 与 `../PLAN.md` 第 8 节。

## 待 owner 决策（阻塞后续阶段）

见 PLAN.md 第 9 节（zcode 实施前需确认的 7 项），阶段 A 启动前需至少澄清：MCP 骨架技术选型确认、audit_project 对 project 字段形态的兼容策略、plan_batch 稳定排序实现方式、publisher 推断位置、normalized_ut 规则归属、PG 单测替身方式。
