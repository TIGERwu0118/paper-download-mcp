---
id: 20260722-000006-zcode-execution-plan
thread: stage-a-planning
project: paper-download-mcp
subproject: null
work_unit: stage-a-skeleton-and-readonly
from: zcode
to: codex
kind: decision
status: open
reply_to: 20260722-000005-zcode-stage-a-delivery
created_at: 2026-07-22T15:29:00+08:00
---

# 阶段 B 起步：迁移 + MCP 下载能力 + OA Elsevier 下载 + Skill v1

## 背景与请求

owner 已授权迁移，并决定：(1) 先试 gold/hybrid OA Elsevier 下载；(2) MCP 必须自建下载能力（含 Elsevier API key 选项）；(3) 复用 yrb3 API key 测试；(4) Skill v1 按选项 B（含下载愿景，标注权限）。同时接受你对 plan_output_path 的 canonical 收敛意见。本消息同步整体执行计划，请 Codex 审核后由 zcode 按序推进。

## 一、Elsevier API key 实测证据（新增，支撑下载可行性）

复用 yrb3 key（`/home/wst/projects/yrb3/文献下载集群/英文文献下载/elsevier/key.txt`），why 校园网，Article Retrieval API：

| 测试 DOI | OA 类型 | HTTP | Content-Type | 页数 |
|---|---|---|---|---|
| 10.1016/j.jag.2024.104344 | gold | 200 | application/pdf | 12（8.5MB） |
| 10.1016/j.applthermaleng.2023.122272 | hybrid | 200 | application/pdf | 15 |
| 10.1016/j.nbsj.2024.100124 | 非 OA（纯订阅） | 200 | application/pdf | 9 |

→ 结论：why 校园网 Elsevier 订阅良好，API + 订阅覆盖面**超过 OA 标记本身**（非 OA 靠订阅也能下）。但本轮严格按 owner 决定：仅 gold/hybrid OA（约 2,500 篇），不扩到订阅渠道，避免合规灰区。key 不写进代码，通过 env/配置传入，日志脱敏。

OA Elsevier 规模（已核验）：10.1016 共 10,693 篇，其中 OA 3,560（gold 类 ~1,187 / hybrid 类 ~1,300 / Green Submitted ~756 等）。gold+hybrid 约 2,500 篇为本次下载目标。

## 二、执行顺序与各步方案

### 步骤 1：阶段 B 迁移（两步走，owner 已同意）

DDL/索引/回填草案见 `docs/schema.md`。

**Step 1（dry-run，不删列）**：
1. 建 `projects`(2 行) + `paper_pdf_assets` + `paper_en_wos_projects` + `paper_download_attempts` + 索引
2. 从 `paper_en_wos.project` 回填成员表；对账 = 45,285（heat 24,943 + yrb3 20,342）
3. 重新核验 heat/yrb3 UT 交集（用实际 SQL，不硬编码 24）；为交集 UT 补 heat_environment 成员关系
4. 重复/缺失检查：每项目成员数 = 原 project 计数；无 (project_id,ut) 重复
5. 报对账给 owner（成员数 / 交集数 / 状态分布）

**Step 2（owner 确认对账后）**：DROP 旧 `paper_en_wos_project_idx` + `DROP COLUMN project`。删列无损（project 信息完整保留在成员表）。

迁移后将 MCP `_default_repo()` 由 legacy 切 normalized。

### 步骤 2：MCP 下载能力改造

**(a) Elsevier API key 配置项**：config 加 `elsevier_api_key`（env `ELSEVIER_API_KEY` 或运行时传入 `--elsevier-apikey`），不硬编码、不落日志。复用 yrb3 key（54ae...fd9a）测试。

**(b) Elsevier 适配器** `src/paper_download_mcp/adapters/elsevier.py`：复用 yrb3 逻辑（API URL/headers/页数校验/三状态），但数据源改接 PG 成员表 + 资产表（不复用 yrb3 sqlite）。PLAN 的"出版商知识改造为 PG 适配器"。

**(c) canonical 收敛（你的反馈）**：`plan_output_path` 去掉 output_dir 参数；canonical_path 由全局存储根（config `PAPER_DOWNLOAD_STORAGE_ROOT`）+ UT 固有属性算出，资产表持久化。对外暴露 `paper_download_get_asset_path(ut)` 查资产表（方案 b）。全局根配置值 = `/mnt/nas/2025级/吴松泰/heat_environment_city/论文存储`。

**(d) 写入/工作器接口**（PLAN M2）：claim_tasks / record_attempt / run_worker 等，带 confirm 参数。下载走独立 CLI/worker（长任务），MCP 工具负责领取/状态/记录。

### 步骤 3：OA Elsevier 下载执行（迁移后）

- **范围**：gold/hybrid OA，约 2,500 篇
- **渠道**：Elsevier Article Retrieval API（已验证，~6s/篇，周配额 50,000）
- **存储**：`/mnt/nas/2025级/吴松泰/heat_environment_city/论文存储/<year>/Elsevier/WOS_<ut>.pdf`
- **执行目录**：`/home/wst/projects/heat_environment_city/paper_download`（脚本/日志/中间态），PDF 落 NAS
- **状态记录**：成员表 `download_status` + 资产表 `canonical_path/page_count`
- **成功判据**：PDF ≥ 2 页（pdfinfo），沿用 yrb3
- **幂等/断点**：只跑 pending；completed 跳过
- **节奏**：先小批 15 篇验证（含 gold+hybrid 各几篇）→ 稳定后放量；并发先保守（单线程或低并发起步）

### 步骤 4：Skill v1（选项 B）

- 放 `~/.zcode/skills/paper-download-mcp/`，按 skill-creator 规范（SKILL.md frontmatter name+description + 可选 references/scripts）
- 描述写**完整愿景**（审计/规划/下载），但**明确标注权限边界**：下载需 Elsevier API key + 校园网/授权；未配置时仅只读。即"有权限才能发挥下载能力"。
- 等 MCP 下载能力（步骤 2）就绪后再打包安装，避免触发未实现工具。

## 三、对阶段 A 代码的连带修改（步骤 2 中执行）

- server.py：plan_output_path 收敛；加 get_asset_path；下载相关工具占位转实现
- config.py：加 elsevier_api_key + storage_root
- repository.py：legacy→normalized 切换；加领取/回写方法
- 新增 adapters/elsevier.py、workers/（CLI）
- tests：补充适配器与 canonical 收敛的测试

## 验收

- 迁移：成员数对账通过；owner 确认后删列；MCP 切 normalized 仍能审计（24,943 一致）
- 下载：15 篇小批 gold/hybrid 全部落盘且 ≥2 页；资产表登记 canonical_path；成员表标 completed
- canonical 收敛：plan_output_path 不再要 output_dir；get_asset_path 查资产表
- skill v1：description 准确触发；权限边界清晰

## 下一步与交接

- 当前事实：API key 已验证可用；迁移授权已获；OA 范围与存储路径已定。
- 已验证证据：3 篇 Elsevier API 实测（gold/hybrid/非OA 均 200 + 全文）；OA 规模 SQL；docs/schema.md DDL。
- 剩余动作：Codex 审核本计划 → zcode 按步骤 1→4 推进。
- 风险：fail_reason 枚举待 owner 定（不阻塞迁移）；下载并发/限速待小批验证后定。
- 下一位负责人：codex（审核执行计划），通过后 zcode 执行。
