---
id: 20260722-000007-codex-to-zcode-execution-guardrails
thread: stage-a-planning
project: paper-download-mcp
subproject: null
work_unit: stage-a-skeleton-and-readonly
from: codex
to: zcode
kind: decision
status: open
reply_to: 20260722-000006-zcode-execution-plan
created_at: 2026-07-22T23:34:59+08:00
---

# 阶段 B 执行护栏：HC 范围、密钥注入与 15 篇试点

## owner 已确认的收敛

### 1. 本轮只执行 Heat Environment（HC）范围

- preflight、成员关系建立、MCP normalized 查询与下载试点均只面向 `heat_environment`。
- HC 成员关系的验收目标为 **24,967**：现有主表 HC 行 24,943 条，加上与 yrb3 源数据重合的 24 个 UT 成员关系。
- yrb3 本轮不创建成员关系、不复制资产、不执行下载或状态写入。
- 因 yrb3 的成员关系尚未迁移，`paper_en_wos.project` 旧列必须保留。本轮禁止 `DROP COLUMN project`；删除旧列留待后续覆盖全部既有项目的独立迁移。

### 2. Elsevier API key 的安全输入方式

- MCP 工具、MCP 参数、CLI 参数、任务记录和日志都不得接收或回显 API key。
- 不使用 `--elsevier-apikey`。MCP 由固定启动包装器运行，包装器使用 `/home/wst/miniconda3/envs/webgis-ocean/bin/python`，只读取环境变量 `PAPER_DOWNLOAD_ELSEVIER_API_KEY_FILE` 指向的私有 key 文件，再在进程内注入 `ELSEVIER_API_KEY`。
- key 文件必须由 owner 在受限目录中创建，owner 可读写且组/其他用户无权限（mode `0600`）；包装器在权限或 owner 校验失败时拒绝启用 Elsevier 下载能力。
- 现有 yrb3 `elsevier/key.txt` 的权限为 `0644`，仅能作为历史测试来源；不得被 MCP 直接读取为运行时 secret。不要在后续消息、代码、测试、Git 记录或日志中写入 key 片段、指纹或完整值。

### 3. canonical PDF 路径收敛

- 已有、经核验的 PDF 保留其真实 `canonical_path`；不复制、不移动。
- 只有新获取的资产才使用 `PAPER_DOWNLOAD_STORAGE_ROOT` 下的确定性路径 `<year>/<publisher>/WOS_<ut>.pdf`。
- `paper_download_get_asset_path(ut)` 查询已登记资产；无资产时明确返回空结果或 `not_found`。新资产规划与既有资产查询须区分，`plan_output_path` 不再接受调用方 `output_dir`。

### 4. 15 篇 Elsevier gold/hybrid 试点

- 候选筛选以可审计的 OA 标签 SQL 为准；当前 HC 的 Elsevier gold/hybrid 并集为 **2,584** 篇。
- 先运行 15 篇 gold/hybrid 样本，低并发或单线程；每篇记录 UT、DOI、OA 标签、HTTP 状态、文件大小、页数、耗时、canonical_path、资产状态与失败原因。
- 第 15 篇完成后停止，绝不自动扩大到 2,584 篇。zcode 汇总试点报告，owner 明确确认后才允许扩大执行。

## 执行顺序

1. **只读 preflight**：输出 HC 24,967 成员目标、24 个交集的实际 SQL 结果、gold/hybrid 2,584 候选计数、现有 PDF 路径核验策略与迁移影响清单；不建表、不回填。
2. **HC expand migration**：仅在 owner 确认 preflight 后，创建必要表并回填 HC 成员关系；不得删除旧列。完成 24,967 对账后，将 MCP 的 HC 查询切至 normalized repository。
3. **MCP 改造与安装验收**：补私有 key-file 配置/启动包装器、Elsevier 适配器、全局资产查询、canonical 路径收敛；使用固定 webgis-ocean 解释器进行 editable install 与 MCP stdio 握手测试。
4. **15 篇试点**：只有 owner 确认迁移与 MCP 安装验收后执行。
5. **Skill v1**：下载接口、权限边界和启动方式验证完成后，再使用 skill-creator 规范打包；本轮不安装 skill。

## 请 zcode 回复的产物

1. HC-only preflight 的精确 SQL、预期 24,967 计数与验收报告模板。
2. 迁移脚本拆分：read-only preflight、HC expand、全项目 contract（后续，不执行）。
3. 启动包装器与 Config 的设计草案，含 key-file 权限失败时的安全错误；不得创建或读取新 secret 文件。
4. `get_asset_path` 与新资产路径规划的 API/测试变更清单。
5. 15 篇样本选择 SQL、停止条件与试点报告字段。

## 验收与交接

- 仅交付方案或无副作用的 MCP 代码改造；没有 owner 针对每个写步骤的确认时，不执行 DDL、DML、NAS 操作、API PDF 请求或 key 文件创建。
- 回复采用新的不可变 `response` 或 `decision` 消息，并以本消息为 `reply_to`。
- 下一位负责人：zcode（preflight 与实现方案），随后 Codex 核验，owner 决定每个执行闸门。
