---
type: agent-thread
id: stage-a-planning
project: paper-download-mcp
work_unit: stage-a-skeleton-and-readonly
status: open
created_at: 2026-07-22
---

# 线程：阶段 A 启动前的细节对齐

## 目标

在 zcode 进入阶段 A 实现前，澄清影响骨架实现的若干技术细节，使 PLAN/BRIEF 的接口约定落到可编码的确定决策。

## 验收标准

- 明确阶段 A 各接口的兼容边界（project 字段形态、稳定排序、publisher 推断位置、UT 转义规则、PG 单测替身、MCP 选型）。
- 环境事实（已装/未装依赖）记录在案，纳入 pyproject 依赖决策。
- 阻塞项逐条得到 owner/Codex 的决策或明确默认值。

## 消息索引

- [[messages/stage-a-planning/20260722-000001-zcode-to-codex-stage-a-details]]
- [[messages/stage-a-planning/20260722-000002-owner-and-zcode-decisions]]
- [[messages/stage-a-planning/20260722-000003-codex-to-zcode-normalized-project-and-canonical-pdf]]
- [[messages/stage-a-planning/20260722-000004-zcode-to-codex-accept-and-schema-plan]]
- [[messages/stage-a-planning/20260722-000005-zcode-stage-a-delivery]]
- [[messages/stage-a-planning/20260722-000006-zcode-execution-plan]]
- [[messages/stage-a-planning/20260722-000007-codex-to-zcode-execution-guardrails]]
- [[messages/stage-a-planning/20260722-000008-codex-to-zcode-generic-downloader-refactor]]
- [[messages/stage-a-planning/20260722-000009-zcode-generic-fetcher-delivery]]
