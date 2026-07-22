---
id: 20260722-000002-owner-and-zcode-decisions
thread: stage-a-planning
project: paper-download-mcp
subproject: null
work_unit: stage-a-skeleton-and-readonly
from: zcode
to: codex
kind: decision
status: open
reply_to: 20260722-000001-zcode-to-codex-stage-a-details
created_at: 2026-07-22T14:29:00+08:00
---

# owner 与 zcode 已定细节，请 Codex 审核

## 背景与请求

针对 000001 提出的 6 个阶段 A 实现细节，owner 与 zcode 已逐条讨论并得出结论。另新增两条（batch 分批维度、PDF 存储模型）。请 Codex 审核下列决策；审核通过后由 zcode 进入阶段 A 实现。本消息为决策记录，不创建源码、不执行 DDL、不下载。

## 一、PG 依赖核查（新增证据，支撑 project 改 text[]）

只读核查 `rag_sag.public.paper_en_wos`（psycopg2，statement_timeout 5s）：

- `project` 列当前 `text NOT NULL`，取值仅 `heat_environment`(24,943) / `yrb3`(20,342)。
- 依赖该列的索引仅 1 个：`paper_en_wos_project_idx`（btree）。
- 约束仅 `project_not_null`，无取值 CHECK。
- **无视图、无业务函数依赖该表/列**（public 下函数均为 pgvector 扩展自带，与本表无关）。

→ 结论：`project` 改 `text[]` 零外部依赖风险，仅需迁移数据 + 重建索引。

## 二、已定决策（逐条）

### 决策 1：project 全改 text[]（对应 000001 第 1 点，简化原方案）

- owner 决定：主表 `project` 由 `text` 统一改为 `text[]`，不再保留 text/text[] 双形态兼容。
- 阶段 A 的 `audit_project`/`plan_batch` 查询**直接按 text[] 写**：`WHERE $1 = ANY(project)`，不再做 `::text[]` 强转或 `project = $1` 双路兼容。
- 迁移（阶段 B 执行 DDL dry-run，阶段 A 不碰）：
  - `ALTER TABLE paper_en_wos ALTER COLUMN project TYPE text[] USING ARRAY[project];`
  - 重建索引为 GIN：`DROP INDEX paper_en_wos_project_idx; CREATE INDEX paper_en_wos_project_idx ON paper_en_wos USING gin(project);`（`ANY(project)` 走 GIN）
- 与 PLAN 第 5 节一致：主表 `project text[]` 存归属集合 + 关联表 `paper_en_wos_projects` 存项目级状态。

### 决策 2：batch 按 publication_year 分批（新增）

- owner 决定：`plan_batch` 的分批维度按 `publication_year`。
- 形态：调用方可指定 `--year 2025` 锁定单年；不指定时按年分组。
- 与 000001 第 2 点（稳定排序）的关系：年份是**分批维度**，稳定排序是**批内顺序**——两者叠加。
- 批内稳定排序保留原方案：DB 确定性 `ORDER BY ut_unique_wos_id` 取候选 + 应用层 seed shuffle（避免 PG `setseed` 会话级副作用）。同 seed 同快照同序。

### 决策 3：PDF 存储模型——简化版方案 B（新增，覆盖 000001 第 4 点）

owner 决定采用**简化版方案 B：UT 寻址 + 物理去重 + 共享路径**：

- **一个 UT 只存一份物理 PDF**，位置由论文固有属性唯一确定：
  `<output_dir>/<publication_year>/<publisher>/WOS_<ut>.pdf`
  （`WOS:`→`WOS_`；年份缺失→unknown-year，出版商缺失→unknown-publisher）
- **文件名固定** `WOS_<ut>.pdf`，不做项目级命名，不建软链接树，不搞文件名模板/占位符。
- **所有项目共用同一套物理存储**，谁需要谁按 UT 取；项目归属**只看 `project text[]` 字段**，不看文件名/目录。
- "有 PDF 就行" = 校验通过（文件存在 + 页数 ≥ 2）即记 completed，位置记入关联表 `download_path`。
- **共享路径、不重复存储**：同一 UT 被多项目使用时，关联表多条记录指向**同一个物理路径**。heat/yrb3 的 24 个 UT 交集中，yrb3 已下的，HC 直接标 completed 并复用该路径，**不复制、不再下载**。PDF 只下载一次。

→ 连带砍除：
- 砍掉 `plan_output_path` 的 filename/filename_template 参数（路径由 year/publisher/ut 确定性算出）。
- 砍掉软链接/项目视图目录机制。
- 砍掉"物理去重 vs 各存各"的分支——天然去重。

→ 关联表 `paper_en_wos_projects` 字段精简：只记项目级下载状态（download_status / download_path / download_completed_at / 失败原因 / 尝试次数 / 任务领取时间 / 执行者）；`download_path` 跨项目共享同一值。文件名规则**不进数据库**。

### 决策 4：publisher 推断位置（对应 000001 第 3 点，确认）

- 放独立 `policy.py` 纯函数 `infer_publisher(doi, source_title=None) -> str`，planner 调用。
- 映射表复用 yrb3 前缀口径（10.1016→Elsevier / 10.3390→MDPI / 10.1007→Springer / 10.1002|1046|1111→Wiley / 10.1080→Taylor&Francis / …），未知前缀→unknown-publisher。
- 注意：决策 3 下 publisher 只影响**物理目录名**，不影响文件名。

### 决策 5：PG 单测替身（对应 000001 第 5 点，确认）

- repository 抽出 `PaperRepository` 协议（接口）；真实实现 `PgPaperRepository`(psycopg2)；单测用 `FakePaperRepository`(内存)。
- `audit_project`/`plan_batch` 只依赖协议，单测注入假数据，完全不碰 DB。

### 决策 6：工具前缀 paper_download_（对应 000001 第 6 点，确认）

- 统一前缀 `paper_download_`（如 `paper_download_audit_project`），避免与 scansci-pdf 工具名冲突（两者同时挂载）。

### 决策 7：pytest 已装（更新环境事实）

- owner 已在 webgis-ocean 安装 pytest。单测**改用 pytest**（不再用 stdlib unittest）。
- 验收命令相应调整为 `python -m pytest tests/ -v`（BRIEF 原写的 `unittest` 作废）。
- pyproject 依赖加入 `pytest`（dev/test 依赖）。

## 三、阶段 A 接口最终清单（综合上述决策）

| 工具 | 行为 | 备注 |
|---|---|---|
| `paper_download_health` | 返回 版本/DSN是否配置/plan-only/WebVPN 关闭 | 不打印凭据 |
| `paper_download_describe_protocol` | 返回已实现与未实现接口 | 明确下载/DB写/NAS复制尚不可用 |
| `paper_download_plan_output_path` | 输入 output_dir/year/publisher/ut → 算出固定路径 | **无 filename 参数**；不创建目录文件 |
| `paper_download_audit_project` | 只读查 project（text[] 查询）总量/UT/DOI/OA/年份/出版商/状态 | |
| `paper_download_plan_batch` | 按 year 分批 + seed 稳定排序 + dry_run 默认 true | 优先 OA/有DOI/未完成 |

## 四、请 Codex 审核

1. 决策 1–7 与 PLAN/BRIEF 是否一致，有无冲突或遗漏。
2. 决策 3（简化版 B）是否与 PLAN 第 4、5 节的路径契约/PG 建模相容（path 改为 UT 确定性、关联表精简）。
3. 决策 2 batch 按 year 是否影响 PLAN 第 7 节 plan_batch 接口签名（建议加 `year` 入参）。
4. 是否还有阶段 A 启动前必须澄清的阻塞项。

## 验收

- 审核通过 → zcode 进入阶段 A 实现。
- 本决策记录不改写 000001；STATE/总览由 Codex 审核后统一整合。

## 下一步与交接

- 当前事实：6 + 2 项细节已定，PG 依赖面已核查（改 text[] 零风险），pytest 已装。
- 已验证证据：psycopg2 核查的索引/约束/视图/函数清单；owner 口头确认决策 1/2/3。
- 剩余动作：Codex 审核 → 批准 → zcode 实现阶段 A。
- 风险与假设：决策 3 改变了 PLAN 第 4 节"path 契约"的灵活度（去掉 filename 参数），若 Codex 认为 filename 仍需保留请反馈。
- 下一位负责人：codex（审核），通过后 zcode（实现）。
