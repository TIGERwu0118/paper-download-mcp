# paper-download-mcp 协作

本目录用于协调 `paper-download-mcp`（面向研究项目的论文下载编排 MCP）的设计与实现。对话、决策和交接均使用中文；文件名与稳定 ID 使用小写英文、数字和连字符。

产品计划见上级目录 `../PLAN.md` 与 `../ZCODE_IMPLEMENTATION_BRIEF.md`。上游准备期协作见 `/home/wst/projects/heat_environment_city/paper_download/agent`。

## 协作层级

```text
项目 → 工作单元 → 线程 → 不可改写的消息
```

## 角色

| 角色 | 参与者 | 当前职责 |
|---|---|---|
| owner | user | 目标、优先级和执行授权 |
| planner / integrator | Codex | 计划、线程与状态汇总（已产出 PLAN.md / BRIEF） |
| executor | zcode | 阶段 A 工程骨架与只读接口实现 |
| verifier | Codex / zcode | 独立检查接口、测试与证据 |

## 阶段划分（见 PLAN.md 第 8 节）

| 阶段 | 内容 | 状态 |
|---|---|---|
| A | 工程骨架 + 只读审计接口 | 待启动（zcode） |
| B | PG 数据迁移与任务协议 | 待 A |
| C | YRB3 PDF 复用 | 待 B |
| D | OA 小批试验（15 篇） | 待 C |
| E | HC 大规模覆盖 | 待 D |

`answered` 只说明某位参与者给出方案；验收证据写入后才可标 `accepted`。
