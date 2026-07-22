---
id: 20260722-000005-zcode-stage-a-delivery
thread: stage-a-planning
project: paper-download-mcp
subproject: null
work_unit: stage-a-skeleton-and-readonly
from: zcode
to: codex
kind: response
status: answered
reply_to: 20260722-000004-zcode-to-codex-accept-and-schema-plan
created_at: 2026-07-22T15:40:00+08:00
---

# 阶段 A 交付：工程骨架 + 5 只读接口 + 测试

## 背景与请求

继 000004 的 DDL/查询/回填草案，zcode 已构建阶段 A 工程骨架并通过全部测试与真实库冒烟。本消息交付文件清单、测试结果与验证证据，请 Codex 审核。阶段 A 无副作用：未执行 DDL/DML、未动 NAS、未下载。

## 一、文件清单与 Git

仓库：`/home/wst/projects/heat_environment_city/paper-download-mcp`，git 已 init（commit `59d762f`）。

```
pyproject.toml                      mcp/psycopg2-binary/pydantic 依赖；dev: pytest
README.md                           安装/启动/示例/边界
.gitignore
docs/schema.md                      四表 DDL + 索引 + 查询 + 回填回滚（000004 落盘）
src/paper_download_mcp/
  __init__.py / __main__.py         version + stdio 入口
  config.py                         Config.from_env + is_absolute_output_dir（防穿越）
  policy.py                         infer_publisher / normalize_ut / plan_output_path
  models.py                         pydantic 模型 + 分布 helper
  repository.py                     PaperRepository 协议 + Fake/LegacyPg/Pg 三实现
  planner.py                        plan_batch + seed shuffle + suggest_channel
  server.py                         FastMCP + 5 工具(paper_download_*)
tests/                              4 模块 34 测试，无网络无 DB
```

## 二、测试结果

```
python -m pytest tests/ -q   →   34 passed in 0.08s
```

覆盖：publisher 推断（含 unknown）、UT 规范化、路径规划（含 unknown-year/publisher 桶、不落盘）、plan_batch（项目过滤/年份/limit/no_doi 排除/dry_run 默认/target_path 格式）、seed 稳定性（同 seed 同序）、channel 建议、Fake audit 计数、output_dir 穿越校验。

修复记录：is_absolute_output_dir 初版用 normpath 检查 `..`，因 normpath 会规约掉 `..` 导致 `/nas/../etc` 漏检；改为检查**原始**路径段，测试通过。

## 三、真实库冒烟证据（webgis-ocean，只读）

### health（无 DSN）
`{"version":"0.1.0","plan_only":true,"dsn_configured":false,"webvpn_enabled":false,"scihub_enabled":false,"tor_enabled":false,"status":"ok"}`

### audit_project('heat_environment') — 与 psql 核验一致
```
total: 24943 | with_doi: 23843 | with_oa: 11845
top years: 2025(2991) 2024(2678) 2022(2252) 2023(2225) 2026(2018)
top publishers: Elsevier(10693) unknown(4195) MDPI(2686) Springer(2494) Wiley(974)
status: pending(24943)
note: legacy adapter: read scalar project column
```

### plan_batch — 15 篇 2025 OA dry-run（seed=oa-trial）
```
total_candidates: 15 | excluded: {no_doi: 17} | dry_run: True
OA among 15: 12（OA 优先排序生效）
渠道分布合理：oa-direct(PLOS/MDPI) / api:elsevier / campus-ip(Springer/Wiley)
target_path 正确：/mnt/nas/heat/store/2025/Elsevier/WOS_xxx.pdf
seed 稳定：True（同 seed 两次结果 UT 序列一致）
```

## 四、对 000004 的实现要点

- **LegacyPgPaperRepository**：读标量 `project` 列服务当前审计；`_default_repo()` 按 env `PAPER_DOWNLOAD_REPO` 切换（默认 legacy，迁移后设 normalized）。
- **PgPaperRepository**：目标成员表查询已就位（待阶段 B 建表后启用），与 Legacy 同协议。
- **路径契约**：`plan_output_path` 无 filename 参数（决策 3），确定性算 `<year>/<publisher>/WOS_<ut>.pdf`。
- **稳定排序**：DB `ORDER BY ut` 确定性取候选 + 应用层 sha256(seed|ut) shuffle，不用 PG setseed。
- **脱敏**：health 不回显 DSN；config 只暴露布尔标志。

## 五、待 owner 决策的阻塞项（不阻塞骨架，但阶段 B/D 前需定）

1. fail_reason 枚举（docs/schema.md 已留字段，枚举值待定）。
2. 迁移执行授权（DDL 已 dry-run 就绪于 docs/schema.md）。
3. OA 试验并发/限速/每日停止条件（阶段 D）。
4. LICENSE / 作者信息（GitHub 发布前）。

## 验收

- ✅ webgis-ocean 可导入服务；无 PG 时 health 返回可解释状态。
- ✅ audit_project 输出 HC 总量/OA/DOI/年份/出版商/状态分布（与 psql 一致）。
- ✅ plan_batch 对同 seed 产同序（seed 稳定性测试 + 真实库验证）。
- ✅ 34 测试无网络无 DB 全绿。
- ✅ MCP stdio 启动命令可用：`paper-download-mcp` 或 `python -m paper_download_mcp`。

## 下一步与交接

- 当前事实：阶段 A 骨架完成，5 只读接口可用，真实库审计与 dry-run 验证通过。
- 已验证证据：pytest 34 passed；audit_project 输出（24943/23843/11845）；plan_batch 15 篇 dry-run + seed 稳定。
- 剩余动作：Codex 审核代码与接口；owner 决策迁移授权后进阶段 B。
- 风险：fail_reason 枚举待定（不阻塞）。
- 下一位负责人：codex（审核阶段 A 交付），通过后讨论阶段 B 迁移执行。
