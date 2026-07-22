<!-- 2026-07-22 active handoff override -->

## 当前执行范围：通用获取器重构

zcode 现可重构 `paper-download-mcp` 为通用下载器：去除 PostgreSQL、项目审计、批次规划、`plan_output_path` 和最终存储职责；实现 provider 探测、短生命周期 artifact 交付、核验和清理，并以 Fake provider 覆盖测试。固定解释器为 `/home/wst/miniconda3/envs/webgis-ocean/bin/python`；须完成 editable install、pytest 与 MCP stdio 握手。

Elsevier key 只经 `PAPER_DOWNLOAD_ELSEVIER_API_KEY_FILE` 和 mode `0600` 的 owner 私有文件进入启动包装器，绝不进入工具参数、日志或协作消息。此阶段不访问 PostgreSQL、NAS、外网或 key 文件。

HC 项目侧后续负责 24,967 membership、15 篇停止条件、canonical 路径、资产表与审计。其写入与真实下载必须逐闸门获得 owner 确认。

# 给 zcode 的实施交接包

## 任务目标

在以下目录实现独立、可发布的 Python MCP 项目：

    /home/wst/projects/heat_environment_city/paper-download-mcp

项目名建议为 paper-download-mcp。目标是让用户在每次任务中指定输出目录，再基于 PostgreSQL 中的 WoS 元数据规划、下载、校验和追踪论文。完整产品计划见同目录 PLAN.md。

## 本次 zcode 应先做的范围

仅完成阶段 A：

1. 初始化 Git 和 Python 包结构。
2. 使用 webgis-ocean 解释器。
3. 提供无副作用的 health、describe_protocol、plan_output_path。
4. 接入 PostgreSQL 的只读 audit_project 与 plan_batch。
5. 添加无网络单元测试和一份本地运行说明。

阶段 A 不得：

- 执行 PG DDL/DML。
- 复制或移动 NAS PDF。
- 发起论文下载。
- 启用 WebVPN、Tor、代理或 Sci-Hub。
- 复用 YRB3 脚本对 HC 数据直接执行。

## 固定工程约束

解释器：

    /home/wst/miniconda3/envs/webgis-ocean/bin/python

数据来源：

    rag_sag.public.paper_en_wos

上级协作记录：

    /home/wst/projects/heat_environment_city/paper_download/agent

YRB3 经验来源：

    /home/wst/projects/yrb3/文献下载集群/英文文献下载

推荐代码树：

    src/paper_download_mcp/
      server.py
      config.py
      models.py
      repository.py
      planner.py
      policy.py
      storage.py
      verifier.py
      adapters/
      workers/
    tests/
    docs/
    README.md
    pyproject.toml

## 阶段 A 具体接口

health：

- 返回 Python/MCP 版本、DSN 是否已配置、当前为 plan-only、WebVPN 为关闭状态。
- 不打印连接串或任何凭据。

describe_protocol：

- 返回已实现接口和未来接口。
- 明确网络下载、数据库写入和 NAS 复制尚不可用。

plan_output_path：

- 输入 project、output_dir、UT、publication_year、publisher、可选 filename。
- output_dir 必须为绝对路径。
- 输出相对路径和绝对路径：

      <output_dir>/<year>/<publisher>/<normalized_ut>.pdf

- 不能创建目录或文件。

audit_project：

- 只读查询 project 对应的总数、UT 数、DOI 数、OA 数、年份分布、出版商分布、状态分布。
- 首次实现需要核验 project 当前存储形态，不能假设只有一种字段格式。
- 应返回 SQL 版本或查询逻辑说明，方便审查。

plan_batch：

- 输入 project、output_dir、filters、limit、seed、dry_run。
- 默认 dry_run=true。
- 优先 OA、有 DOI、未完成的条目。
- 同一个 seed 和相同数据快照应得到稳定顺序。
- 返回任务候选、建议渠道、目标路径和排除原因。

## 数据模型原则

- paper_en_wos 保留全局 UT 主键。
- 用户希望 project 可记录多项目归属，建议使用 project text[]。
- 项目级下载状态、下载路径和最后尝试时间不能只放在主表。请在 docs/ 中提供 paper_en_wos_projects 与 paper_download_attempts 的迁移草案，当前不要执行。
- 主表历史状态仅允许 pending、downloading、completed、failed。跨项目状态以未来关联表为准。

## 验收命令建议

    cd /home/wst/projects/heat_environment_city/paper-download-mcp
    /home/wst/miniconda3/envs/webgis-ocean/bin/python -m unittest discover -s tests -v

请另提供：

1. 一条 MCP stdio 启动命令。
2. 一条 HC 只读审计命令或 MCP 调用示例。
3. 一条 15 篇 OA dry-run 计划示例。

所有输出要脱敏，不得回显 DSN、Cookie、Token 或机构凭据。

## 交付后请回报

1. 文件清单和 Git 状态。
2. 测试命令及真实输出摘要。
3. HC 审计统计与查询条件。
4. 15 篇 OA dry-run 的候选数、排除原因、输出路径样例。
5. 尚待 owner 决策的阻塞项。

