---
type: agent-work-unit
id: stage-a-skeleton-and-readonly
project: paper-download-mcp
status: open
executor: zcode
verifier: codex
created_at: 2026-07-22
---

# 工作单元：阶段 A 工程骨架与只读接口

## 最小契约

- 目标：实现可导入的 Python 包 + MCP server + 无网络单测；提供 health / describe_protocol / plan_output_path / audit_project / plan_batch 只读接口。
- 边界：只读；不执行 PG 写、不动 NAS、不下载、不启用任何网络通道。
- 输入：`../ZCODE_IMPLEMENTATION_BRIEF.md` 的接口定义；`rag_sag.public.paper_en_wos`。
- 期望产物：代码树（src/tests/docs/README/pyproject）、MCP stdio 启动命令、HC 审计示例、15 篇 OA dry-run 示例、迁移草案文档（不执行）。
- 验收：webgis-ocean 可导入服务；无 PG 时 health 返回可解释状态；audit_project 输出 HC 总量/OA/DOI/年份/出版商/状态分布；plan_batch 对同 seed 产同序。

## 阻塞项（启动前需澄清）

见 `../projects/paper-download-mcp.md` 与线程首条消息中的 6 个技术细节点。

## 交接

- 当前事实：PLAN.md 与 BRIEF 已就绪；环境事实（webgis-ocean 含 mcp 1.28.1 / FastMCP / psycopg2-binary / pydantic2 / httpx / typer，无 pytest）已核验。
- 下一步：owner 与 Codex 讨论阻塞项后，zcode 进入实现。
