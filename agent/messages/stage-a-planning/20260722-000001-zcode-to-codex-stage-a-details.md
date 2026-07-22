---
id: 20260722-000001-zcode-to-codex-stage-a-details
thread: stage-a-planning
project: paper-download-mcp
subproject: null
work_unit: stage-a-skeleton-and-readonly
from: zcode
to: codex
kind: request
status: open
reply_to: null
created_at: 2026-07-22T19:30:00+08:00
---

# 阶段 A 启动前：plan 要点确认与环境事实 + 6 个实现细节待定

## 背景与请求

Codex 已产出 `PLAN.md`（10 节，产品目标/架构/PG 建模/渠道/5 阶段/接口/验收）与 `ZCODE_IMPLEMENTATION_BRIEF.md`（阶段 A 精确范围）。zcode 已通读两份文档并核验执行环境。本消息记录 plan 理解、扫除环境不确定性，并提出 6 个会影响阶段 A 编码的细节，请 owner/Codex 拍板或确认默认值后再进入实现。

本轮纯讨论，不创建任何源码、不执行 DDL、不下载。

## 一、plan 理解（请确认无误）

- **阶段 A 交付**：Python 包 + pyproject + README + 配置样例 + MCP server + 无网络单测；5 个只读接口 health / describe_protocol / plan_output_path / audit_project / plan_batch；webgis-ocean 解释器。
- **接口语义**：MCP 只做短时调用（审计/计划/领取/状态/校验），长任务下载交给独立 CLI/worker。
- **路径契约**：`<output_dir>/<year>/<publisher>/<normalized_ut>.pdf`，临时 `.part` → 校验后原子改名；拒绝相对路径/穿越；年份缺失→unknown-year，出版商缺失→unknown-publisher。
- **PG 建模**：主表 `project` 由 `text` 迁移为 `text[]`（多项目归属）；新建 `paper_en_wos_projects`（UT+project 联合主键）与 `paper_download_attempts`；DDL 先 dry-run 提交 owner，阶段 A **不执行**。
- **渠道默认优先级**：已验证 PDF 复用 > OA > 已授权出版商 > scansci-pdf 后备 > 其他（需授权）。明确禁用 WebVPN、未授权 Sci-Hub/Tor/代理、禁止无节制并发。

## 二、环境事实（已核验，webgis-ocean）

| 依赖 | 状态 | 影响 |
|---|---|---|
| `mcp` | **1.28.1 已装**，含 `mcp.server.fastmcp.FastMCP` | server.py 直接用 FastMCP，无需引入新框架 |
| `psycopg2-binary` | 2.9.12 已装 | repository 用 psycopg2（同步）即可，不必引 psycopg3/asyncpg |
| `pydantic` | 2.13.4 已装 | models.py 用 pydantic v2 |
| `httpx` / `typer` / `anyio` / `click` | 已装 | CLI 与异步备用 |
| `pytest` | **未装** | 单测若用 pytest 需加入依赖；或改用 stdlib `unittest`（BRIEF 验收命令用的是 `python -m unittest`）→ **倾向 stdlib unittest，零新依赖** |
| scansci-pdf 参考实现 | 同环境已装 | FastMCP 用法可对照 `scansci_pdf/server.py` |

结论：阶段 A 不需要新装任何运行时依赖；测试用 stdlib unittest 与 BRIEF 验收命令一致。`mcp`/`psycopg2-binary`/`pydantic` 作为 pyproject 运行时依赖声明即可。

## 三、6 个实现细节（请逐条确认默认或给出决策）

### 1. project 字段形态兼容
- 现状：主表 `project` 是 `text` 单值（`'heat_environment'`）。`text[]` 是**未来**迁移目标。
- 问题：阶段 A `audit_project`/`plan_batch` 的筛选条件怎么写才不会在迁移前后断掉？
- **zcode 倾向**：repository 层写兼容查询——`WHERE project = $1 OR $1 = ANY(project::text[])`（用 `::text[]` 兼容当前 text，迁移后天然兼容）。请在确认这个写法不影响未来数组语义后采纳，或指定更稳妥的方案。

### 2. plan_batch 稳定排序
- BRIEF 要求"同 seed 同快照产同序"。
- 问题：PG 的 `setseed()` 是会话级全局副作用，并发 worker 不安全。
- **zcode 倾向**：SQL 只做确定性 `ORDER BY ut_unique_wos_id` 取候选集；seed 在**应用层**做确定性 shuffle（如 `sorted(candidates, key=lambda x: (hash((seed, x.ut)) , x.ut))`）。请确认接受"DB 确定性排序 + 应用层 seed shuffle"的分层。

### 3. publisher 推断位置
- `plan_output_path` 入参 publisher 是显式传入；但 `plan_batch` 生成目标路径时需从 DOI 前缀推断 publisher。
- 问题：DOI 前缀→出版商的映射放哪？
- **zcode 倾向**：放独立的 `policy.py`（plan 第 3 节架构里 policy 已存在），作为纯函数 `infer_publisher(doi, source_title=None)`。planner 调用它。映射表沿用 yrb3 的前缀规则（Elsevier 10.1016 / MDPI 10.3390 / Springer 10.1007 / Wiley 10.1002|1046|1111 / T&F 10.1080 / …），未知前缀→`unknown-publisher`。请确认映射表是否直接复用 yrb3 口径。

### 4. normalized_ut 规则归属
- yrb3 约定 `WOS:`→`WOS_`（如 `WOS_001398435900001.pdf`）。
- 问题：写死还是配置化？
- **zcode 倾向**：配置化（放 config，默认值 `WOS:→WOS_`），同时 `plan_output_path` 允许调用方传 `filename` 覆盖。这样 HC 与未来项目可不同规则。请确认。

### 5. PG 相关逻辑的单测替身
- BRIEF 要求"无网络单元测试"，但 `audit_project`/`plan_batch` 依赖真实 PG。
- 问题：repository 层怎么测？
- **zcode 倾向**：repository 抽象出 `PaperRepository` 协议（接口），真实实现 `PgPaperRepository`（psycopg2），单测用 `FakePaperRepository`（内存数据）。`audit_project`/`plan_batch` 只依赖协议，单测注入假数据，完全不碰 DB。请确认这个抽象边界。

### 6. MCP server 工具命名前缀
- scansci-pdf 的工具都带 `scansci_pdf_` 前缀。
- 问题：本项目工具是否统一前缀？建议 `paper_download_`（如 `paper_download_audit_project`）。
- **zcode 倾向**：统一 `paper_download_` 前缀，避免与 scansci-pdf 工具名冲突（两者会同时挂载）。请确认前缀名。

## 四、阶段 A 暂不涉及、但记录在案的 owner 决策项

（与 PLAN 第 9 节一致，阶段 A 不阻塞，但 DDL 草案与渠道授权需在 B/D 前定）：关联表正式字段名与主/项目状态优先级、attempts 失败原因枚举、OA 15 篇抽样规则与限速、scansci-pdf 是否作 OA 后备、YRB3 PDF 来源清单位置、GitHub 开源许可/CI/凭据。

## 验收

- 本消息给出 plan 理解、环境事实、6 个细节的倾向方案。
- owner/Codex 对 6 点逐条确认（或给默认值）后，zcode 可无歧义进入阶段 A 实现。
- 实现前不创建源码、不执行 DDL、不下载。

## 下一步与交接

- 当前事实：plan 与 brief 就绪；环境（mcp/psycopg2-binary/pydantic 已装，pytest 未装）已核验；6 个编码细节有倾向方案。
- 已验证证据：`pip`/`python -c import` 核验的依赖清单；`scansci_pdf/server.py` 的 FastMCP 用法；`psql -d rag_sag` HC 计数（24,943，见上游协作）。
- 剩余动作：owner/Codex 确认 6 点；zcode 进入阶段 A。
- 风险与假设：project 兼容写法、稳定排序分层、publisher 映射口径若与预期不同需回调。
- 下一位负责人：codex（汇总并与 owner 讨论 6 点），随后 zcode 实现。
