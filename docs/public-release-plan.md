# Public release plan

## 目标

以已有 `master` 发布内容为基础建立公开 `main` 分支，保留已经实现的通用 MCP 和七个英文出版商 provider，同时移除内部交接、数据库和服务器工程资料。

## 保留范围

- `src/paper_download_mcp/`
- `tests/`
- `README.md`
- `pyproject.toml`
- `docs/provider-acceptance.md`
- `LICENSE`

## 不纳入公开快照

- `agent/` 及其交接消息
- 内部实施计划和 ZCode brief
- PostgreSQL 迁移草案
- 日志、数据库、密钥、cookie、临时 PDF
- 未完成或未验收的实验 provider
- `scansci-pdf` 集成；它是独立项目

## 版本化步骤

1. 从已发布 `origin/master` 建立 `main`。
2. 把既有实战规则整理进 provider 验收文档。
3. 让 README、依赖和 provider 注册表与源码一致。
4. 使用离线 fixture 和 mock 浏览器补齐 provider 测试。
5. 在 `webgis-ocean` 环境对每个 provider 做小样本真实 smoke test。
6. 进行一次公开快照检查：路径、密钥、cookie、日志、内部主机名和数据库文件均不得进入提交。
7. 推送 `main`，以后以 `main` 作为公开开发分支；旧 `master` 保留为历史分支。

## 当前明确不做

- 不接 PostgreSQL 或 NAS。
- 不把项目级输出路径交给 MCP。
- 不启用未授权的下载后备渠道。
- 不把 Sci-Hub 类实验代码放入公开版本。
