# 数据库 schema 草案（阶段 B，不执行，待 Codex 审 + owner 批）

## 设计原则

- **UT 寻址 + 物理去重**：一个 UT 只存一份 PDF，canonical 事实全局唯一，多项目共享同一路径。
- **职责分离**：全局元数据（paper_en_wos）、项目归属/状态（成员表）、PDF 资产事实（assets）、尝试审计（attempts）各司其职，不冗余。
- **项目 ID = slug**（如 `heat_environment`），可读且稳定。

## DDL 草案

```sql
-- 0. 项目字典：slug 即主键
CREATE TABLE IF NOT EXISTS public.projects (
    project_id      text PRIMARY KEY,
    display_name    text NOT NULL,
    created_at      timestamptz NOT NULL DEFAULT now()
);

-- 1. 全局 PDF 资产：UT 唯一键，canonical 事实唯一来源
CREATE TABLE IF NOT EXISTS public.paper_pdf_assets (
    ut_unique_wos_id   text PRIMARY KEY,
    canonical_path     text NOT NULL,
    publication_year   integer,
    publisher          text,
    page_count         integer,
    file_size_bytes    bigint,
    sha256             text,
    verified_at        timestamptz,
    source             text,          -- 'reuse:yrb3' / 'oa:mdpi' / 'api:elsevier'
    created_at         timestamptz NOT NULL DEFAULT now(),
    updated_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT paper_pdf_assets_path_not_empty CHECK (length(trim(canonical_path)) > 0),
    CONSTRAINT paper_pdf_assets_pages_positive CHECK (page_count IS NULL OR page_count > 0),
    FOREIGN KEY (ut_unique_wos_id) REFERENCES public.paper_en_wos(ut_unique_wos_id)
);

-- 2. 项目成员关系 + 项目级任务状态
CREATE TABLE IF NOT EXISTS public.paper_en_wos_projects (
    project_id            text NOT NULL,
    ut_unique_wos_id      text NOT NULL,
    download_status       text NOT NULL DEFAULT 'pending',
    download_completed_at timestamptz,
    fail_reason           text,
    attempt_count         integer NOT NULL DEFAULT 0,
    lease_until           timestamptz,
    worker_id             text,
    claimed_at            timestamptz,
    created_at            timestamptz NOT NULL DEFAULT now(),
    updated_at            timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (project_id, ut_unique_wos_id),
    FOREIGN KEY (project_id) REFERENCES public.projects(project_id),
    FOREIGN KEY (ut_unique_wos_id) REFERENCES public.paper_en_wos(ut_unique_wos_id),
    CONSTRAINT pewp_status_check CHECK (download_status IN ('pending','downloading','completed','failed'))
);

-- 3. 尝试审计
CREATE TABLE IF NOT EXISTS public.paper_download_attempts (
    attempt_id       bigserial PRIMARY KEY,
    project_id       text NOT NULL,
    ut_unique_wos_id text NOT NULL,
    channel          text NOT NULL,
    result           text NOT NULL,
    http_status      integer,
    error_class      text,
    source_summary   text,
    file_verified    boolean,
    page_count       integer,
    duration_ms      integer,
    worker_id        text,
    retryable        boolean NOT NULL DEFAULT true,
    attempted_at     timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (project_id, ut_unique_wos_id) REFERENCES public.paper_en_wos_projects(project_id, ut_unique_wos_id)
);
```

## 索引

```sql
CREATE INDEX pewp_project_status_idx ON paper_en_wos_projects (project_id, download_status);
CREATE INDEX pewp_project_year_idx   ON paper_en_wos_projects (project_id) INCLUDE (ut_unique_wos_id);
CREATE INDEX pewp_lease_idx          ON paper_en_wos_projects (lease_until) WHERE lease_until IS NOT NULL;
CREATE INDEX pda_proj_ut_idx         ON paper_download_attempts (project_id, ut_unique_wos_id, attempted_at DESC);
```

## 查询路径（参数化）

- audit_project：`JOIN paper_en_wos_projects m ... WHERE m.project_id=%s`
- plan_batch：`WHERE m.download_status='pending' AND (%s IS NULL OR p.publication_year=%s) ORDER BY OA,DOI,UT`
- 待处理按年：`GROUP BY p.publication_year`
- 租约回收：`WHERE lease_until < now() AND download_status='downloading'`

EXPLAIN 验收：audit/plan 应命中 `pewp_project_status_idx` + 主表 ut 主键。

## 回填与回滚顺序（阶段 B）

1. INSERT projects（heat_environment, yrb3）
2. INSERT 成员表（从 paper_en_wos.project 回填，对账 45,285）
3. 补 24 个交集 UT 的 heat_environment 成员（以实际交集 SQL 核验，不硬编码）
4. 重复/缺失检查
5. 停机窗口：DROP 旧 project 索引 + DROP COLUMN project

回滚：步骤 1–4 失败 ROLLBACK（旧列无损）；步骤 5 前确认所有读路径已切成员表。

## canonical 登记规则

- 来源路径 + 文件存在 + 页数 ≥ 2 三项核验通过才写 paper_pdf_assets。
- 无资产/无效：不写 assets，成员表记 pending/failed。
- 成员表不存 path；"某项目某 UT 是否有 PDF" = JOIN assets 且 verified_at 非空。
- 多项目共享同一 assets 行，不复制不移动。
