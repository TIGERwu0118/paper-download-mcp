<!-- 2026-07-22 architecture amendment: this section overrides conflicting earlier text. -->

## 2026-07-22 架构收敛：通用下载 MCP 与项目集成分离

`paper-download-mcp` 只按 DOI、UT 等标识执行 provider 探测、下载至短生命周期暂存区、PDF 核验与暂存清理。它不连接 PostgreSQL，不接收 `project`、`output_dir`、year、publisher 或最终文件名，不保存 NAS 路径，不持有资产表、批量任务、停止条件或项目级下载审计。

公开接口收敛为 `health`、`list_providers`、`probe(identifier, provider_hint?)`、`fetch(identifier, provider_hint?)`、`verify_artifact(artifact_id)`、`discard_artifact(artifact_id)`。`fetch` 返回 `artifact_id`、`temp_path`、来源、字节数、SHA-256、页数、状态与失败分类。暂存区是 stdio 文件交付机制，不能作为项目资产库。

Heat Environment 集成侧负责候选 SQL、HC 24,967 membership 对账、15 篇 gold/hybrid 停止条件、最终 `<storage_root>/<year>/<publisher>/WOS_<ut>.pdf` 原子落盘、`paper_pdf_assets` 与下载尝试审计。当前授权仅覆盖 MCP 的代码/文档/无网络测试重构；PG DDL/DML、NAS 写入、真实 PDF API 请求与 secret 文件操作继续等待 owner 闸门。

# paper-download-mcp 实施计划

## 0. 本轮交付边界

本轮只形成项目计划与 zcode 实施交接包。不会创建 Python 源码、不会初始化数据库迁移、不会复制 NAS 文件、不会联网下载论文。

目标项目目录：

    /home/wst/projects/heat_environment_city/paper-download-mcp

项目将在后续由 zcode 实现，并预留为可发布到 GitHub 的独立 Python MCP 仓库。

## 1. 产品目标

paper-download-mcp 面向研究项目的论文下载编排。用户每次显式给出输出文件夹、项目名和筛选要求；MCP 读取 PostgreSQL 元数据，生成可审计任务计划，协调合规下载路径和长时间工作器，并记录下载结果。

首个规模化场景为 heat_environment（HC）：

- PG 中 HC 有 24,943 条 WoS 元数据。
- 其中 11,845 条标记为 OA，11,815 条带 DOI。
- 目标是在明确授权与可验证渠道范围内，逐步提升 HC 文献的覆盖率。

## 2. 已确认事实与约束

- 元数据主表为 rag_sag.public.paper_en_wos。
- 主表当前允许的状态值为 pending、downloading、completed、failed。
- 原始 HC 与 YRB3 数据有 24 个 UT 交集。
- 业务上，一个 WoS UT 可以同时属于多个项目。
- 用户倾向将项目归属保存为 project 数组；项目级状态和文件路径仍需要关联表承载，避免一个项目完成状态覆盖另一个项目。
- 远端解释器固定使用：

      /home/wst/miniconda3/envs/webgis-ocean/bin/python

- why 是校园网环境，WebVPN 保持关闭。
- HC 的预定 NAS 根目录为：

      /mnt/nas/2025级/吴松泰/heat_environment_city/论文存储

  真实调用仍由用户参数 output_dir 指定，程序不应写死该路径。

- Sci-Hub 落地页连通性曾完成检查；实际 PDF 请求、Tor 和相关下载策略尚未获得执行授权。
- YRB3 成功经验位于：

      /home/wst/projects/yrb3/文献下载集群/英文文献下载

  其中包含 Elsevier、MDPI、Springer、BMC、Copernicus、Frontiers、PLOS 的下载脚本。后续应提炼为可配置适配器，不能直接连接 HC 的 PG 数据执行。

## 3. 总体架构

参考 scansci-pdf 的分层思路，建议采用以下结构：

    MCP server
      ├── config：环境变量、策略开关、输出目录校验
      ├── models：Pydantic 请求、任务、结果、失败原因模型
      ├── repository：PostgreSQL 查询、原子任务领取、状态回写
      ├── planner：项目审计、渠道排序、批次生成
      ├── adapters：官方/OA/出版商/scansci-pdf 适配器
      ├── storage：目标路径、原子写入、复用复制、冲突处理
      ├── verifier：PDF 大小、结构、页数、可选哈希校验
      ├── worker：长时间下载、重试、租约续期、断点恢复
      └── cli：本地或 tmux 执行、批次监控与维护

MCP 负责短时调用：审计、计划、领取、状态、校验、结果查询。下载工作器采用单独 CLI 或服务进程运行，以便恢复、限速和观察。这样可避免一次 MCP 调用被长期网络任务占用。

## 4. 用户指定输出目录的契约

所有计划和执行工具都必须接收绝对路径 output_dir。建议目标命名规则：

    <output_dir>/<publication_year>/<publisher>/<normalized_ut>.pdf

例如：

    /mnt/nas/2025级/吴松泰/heat_environment_city/论文存储/2024/Elsevier/WOS_000123456700001.pdf

约束：

1. 拒绝相对路径、空路径和路径穿越字符。
2. 年份缺失时进入 unknown-year；出版商缺失时进入 unknown-publisher。
3. 下载写入临时 .part 文件，通过 PDF 校验后原子改名为 .pdf。
4. 状态写为 completed 前，必须确认最终文件存在、非空、可解析且页数大于零。
5. 相同 UT 的已有验证文件优先复用；复制操作只在用户确认后执行，保留来源路径和校验结果。

## 5. PostgreSQL 建模计划

主表 paper_en_wos 继续承载全局论文元数据与全局 UT 主键。

建议分两层表达跨项目关系：

1. 主表 project text[] 记录论文归属项目集合，满足同一 UT 归属多个项目的业务需求。
2. 新建关联表 paper_en_wos_projects，主键为 (ut_unique_wos_id, project)，承载项目级下载状态、目标路径、最近任务和更新时间。
3. 新建 paper_download_attempts，记录每次渠道尝试、时间、worker、错误分类、HTTP/来源摘要、文件校验结果和可重试标记。

迁移须先以 dry-run SQL 和行数对账提交给 owner。当前不执行任何 DDL。

建议的项目级状态生命周期：

    pending -> downloading -> completed
                         -> failed

downloading 需要 lease_until 与 worker_id，以便中断任务在租约过期后回收。主表当前全局状态字段不能单独代表 HC 与 YRB3 两个项目的状态，因此项目状态应以关联表为准。

## 6. 下载渠道与策略

默认优先级：

1. 已验证 PDF 复用：按 UT 核验 YRB3 或其他项目已有 PDF。
2. OA：基于 WoS OA 标记、DOI、官方开放端点和出版商公开 PDF。
3. 已授权出版商：复用 YRB3 的出版商知识，改造成 PG 任务适配器。
4. scansci-pdf：作为可观测后备适配器，保留来源、配置和失败原因。
5. 其他后备渠道：只在 owner 明确授权后启用。

当前明确禁止项：

- 不启用 WebVPN。
- 不在缺少明确授权时发起 Sci-Hub PDF 请求。
- 不启动 Tor，不配置代理绕过限制。
- 不对 24,943 篇执行无节制并发抓取。

## 7. 计划中的 MCP 接口

### M1：只读接口

| 工具 | 关键输入 | 结果 |
| --- | --- | --- |
| health | 无 | 版本、配置、通道可用性、保护状态 |
| audit_project | project | 总数、DOI、OA、年份、出版商、状态分布 |
| plan_batch | project、output_dir、filter、limit、seed、dry_run | 稳定批次、建议渠道、目标路径、预估风险 |
| get_batch_status | batch_id | 计划、领取、成功、失败、待复核统计 |
| verify_pdf | path | 文件大小、PDF 结构、页数、哈希 |
| plan_reuse | project、source_project、output_dir、dry_run | 可复用候选、复制目标与冲突清单 |

### M2：受控写入与工作器接口

| 工具或 CLI | 关键输入 | 结果 |
| --- | --- | --- |
| claim_tasks | batch_id、worker_id、lease_seconds | 原子领取任务 |
| record_attempt | task_id、channel、result | 写入尝试记录 |
| run_worker | batch_id、concurrency、policy | 执行已批准任务 |
| retry_failed | batch_id、reason_filter | 生成受控重试计划 |
| finalize_reuse | reuse_plan_id、confirm | 执行已批准复制并校验 |

所有具有写入或网络副作用的接口都需要显式 confirm 或 execute 参数；默认值为 false。

## 8. 分阶段实施与验收

### 阶段 A：工程骨架与只读审计

由 zcode 创建 Python 包、pyproject、README、配置样例、MCP server、单元测试。

验收：

- 使用 webgis-ocean 解释器可以导入服务。
- 未配置 PG 时健康检查返回可解释状态。
- audit_project 只读输出 HC 的总量、OA、DOI、年份和出版商统计。
- plan_batch 对同一 seed 产生同一候选顺序。

### 阶段 B：数据迁移与任务协议

由 zcode 先提交 SQL dry-run，再等待确认执行。

验收：

- project 数组和关联表成员关系一致。
- 24 个原始 HC/YRB3 UT 交集可被识别。
- 两个 worker 不能领取同一个任务。
- 租约超时任务可以安全回收。

### 阶段 C：YRB3 PDF 复用

由 zcode 清点 YRB3 已成功 PDF，按 UT 核验，生成复制 dry-run。

验收：

- 仅验证合格的 PDF 可进入复制候选。
- 复制后路径符合用户指定 output_dir 的年份/出版商规则。
- 源文件、目标文件、数据库记录的 UT 一致。

### 阶段 D：OA 小批试验

从 HC 选择 15 篇 OA 分层样本。初始并发和速率由 owner 批准后写入配置。

验收：

- 每篇论文都有任务、尝试和最终状态。
- 结果包括实际来源、耗时、失败原因、页数和文件校验。
- 失败项不会无限重试。

### 阶段 E：HC 大规模覆盖

按年份、出版商和渠道分批执行。先 OA，再处理明确授权的其他渠道。

验收：

- 定期输出覆盖率、成功率、复用率、失败原因分布。
- 可中断、可恢复、可审计。
- PG 状态、尝试记录与 NAS 文件三方一致。

## 9. zcode 实施前需确认的决策

1. project 数组是否由触发器、应用层事务或定期同步维护。
2. 关联表的正式字段名，以及主表全局状态与项目级状态冲突时的优先级。
3. paper_download_attempts 的失败原因枚举，例如 no_doi、not_oa、http_403、http_429、pdf_invalid、network_timeout、unsupported_publisher。
4. OA 15 篇试验的抽样规则、并发、单域限速和每日停止条件。
5. 是否允许 scansci-pdf 在 OA 试验中作为后备；Sci-Hub/Tor 的授权边界保持单独决策。
6. YRB3 已有 PDF 的来源清单位置、校验标准，以及复制冲突处理方式。
7. GitHub 发布前的开源许可证、作者信息、CI 和凭据管理策略。

## 10. 当前完成标记

本计划已建立。实现工作尚未开始，等待 zcode 按阶段 A 交付可运行骨架和只读审计能力。

