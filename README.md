# paper-download-mcp

面向研究项目的论文下载编排 MCP：从 PostgreSQL 的 WoS 元数据出发，审计项目、规划下载批次、计算 canonical PDF 路径。当前为**阶段 A：只读骨架**，下载与数据库写入尚未实现。

## 阶段 A 能力（只读）

| 工具 | 说明 |
|---|---|
| `paper_download_health` | 版本、配置标志、保护状态（不回显凭据） |
| `paper_download_describe_protocol` | 已实现 / 未实现接口清单 |
| `paper_download_plan_output_path` | 计算 canonical 路径 `<output_dir>/<year>/<publisher>/WOS_<ut>.pdf` |
| `paper_download_audit_project` | 只读审计：总数/DOI/OA/年份/出版商/状态分布 |
| `paper_download_plan_batch` | 按年分批 + OA 优先 + seed 稳定排序 + dry-run |

**未实现**（阶段 B/C）：claim_tasks / record_attempt / run_worker / retry_failed / plan_reuse / finalize_reuse / verify_pdf。

## 数据模型（目标，见 docs/schema.md）

UT 寻址 + 物理去重：一个 UT 只存一份 PDF，多项目共享同一 canonical 路径。

```
projects              项目字典（slug 主键）
paper_en_wos          全局 WoS 元数据（UT 主键，不含 project）
paper_en_wos_projects (project_id, UT) 成员关系 + 项目级任务状态
paper_pdf_assets      UT -> canonical_path / 页数 / 哈希（全局唯一）
paper_download_attempts 逐次尝试审计
```

阶段 A 用 `LegacyPgPaperRepository` 读当前标量 `project` 列；阶段 B 迁移后切 `PgPaperRepository`（成员表）。

## 安装与运行

```bash
# 解释器（固定）
/home/wst/miniconda3/envs/webgis-ocean/bin/python

# 安装（开发模式）
cd paper-download-mcp
/home/wst/miniconda3/envs/webgis-ocean/bin/python -m pip install -e ".[dev]"

# 跑测试（无网络无 DB）
python -m pytest tests/ -v

# 启动 MCP（stdio）
paper-download-mcp            # 或 python -m paper_download_mcp
```

## 使用示例

```bash
# HC 只读审计
python -c "
from paper_download_mcp.repository import LegacyPgPaperRepository
a = LegacyPgPaperRepository().audit_project('heat_environment')
print(a.total, a.with_doi, a.with_oa)
"
# 预期：24943 23843 11845

# 15 篇 OA dry-run
python -c "
from paper_download_mcp.repository import LegacyPgPaperRepository
from paper_download_mcp.planner import plan_batch
p = plan_batch(LegacyPgPaperRepository(),'heat_environment','/mnt/nas/store',year=2025,limit=15,seed='trial')
print(p.total_candidates, p.excluded)
"
```

## 边界

阶段 A **不**执行：PG DDL/DML、NAS 复制/移动、论文下载、WebVPN/Tor/代理/Sci-Hub。
