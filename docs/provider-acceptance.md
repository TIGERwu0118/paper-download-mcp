# Provider 实战验收摘要

本文档把既有英文论文下载工作的实战结果整理为 provider 约束。它记录的是历史验证证据和已知边界，不承诺出版商页面永久不变，也不包含服务器路径、数据库内容或凭据。

## 统一契约

每个 provider 都通过同一接口工作：

```text
probe(identifier) -> 是否可能匹配
fetch(identifier) -> 暂存 PDF 或结构化失败
verify_artifact(artifact_id) -> 文件、页数、大小和 SHA-256
```

最终项目路径、项目归属、批量任务、PostgreSQL 状态和 NAS 落盘不属于本 MCP。

## 已验证渠道

| Provider | DOI 前缀 | 已验证方法 | 主要边界 |
|---|---|---|---|
| Elsevier | `10.1016/` | Article Retrieval API，`Accept: application/pdf` | 订阅范围决定结果；摘要页通常只有 1 页，应判为失败而不是全文 |
| MDPI | `10.3390/` | 浏览器打开文章页，提取 PDF 链接并捕获原生下载 | 直接 requests 容易被 403；页面结构变化时需更新提取规则 |
| Springer | `10.1007/` | 文章页获取 cookie 和 Referer，再用 requests 下载 | 期刊文章与会议章节权限不同；`978-*` 章节可能没有订阅 |
| Frontiers | `10.3389/` | 使用重定向后的真实文章 slug，将 `/full` 转为 `/pdf` | 不能只依据 DOI 中的期刊缩写拼接路径 |
| PLOS | `10.1371/` | 期刊前缀映射到 journals.plos.org 的 printable PDF | 新期刊需要补充映射；未知期刊不应猜测路径 |
| Copernicus | `10.5194/` | 文章页重定向后，结合 DOI 后缀构造 PDF 地址 | 文章页结构或 PDF 命名变化时需重新验证 |
| BMC | `10.1186/` | 复用 Springer 风格的下载按钮、cookie 和 Referer | 老格式文章可能已下线；不能将找不到按钮视为代码必然错误 |

## 历史样本证据

- Elsevier 的随机样本曾观察到约 45% 的 API 成功率；失败主要来自未订阅期刊，而非单纯网络错误。
- MDPI 的多个期刊样本已验证浏览器下载模式；直接 HTTP 请求被反爬拦截属于已知现象。
- Springer 的期刊文章、老格式文章和会议章节表现不同，不能用一个成功率覆盖全部 DOI。
- Frontiers、PLOS、Copernicus 和 BMC 的历史批次已经跑通对应下载脚本，但仍需在新 MCP 中用 mock 浏览器和少量真实样本复核。

## 公开版本的验收边界

提交 provider 代码前至少应完成：

1. DOI 前缀路由测试；
2. 页面解析和 URL 构造的离线 fixture 测试；
3. HTTP 403/404/429/5xx、摘要页和无效 PDF 的失败分类测试；
4. 每个 provider 至少一个受控真实样本验证；
5. 日志不输出 key、cookie、完整响应正文或内部路径。

真实下载应由调用项目决定并限速，不能把一次样本成功解释为全量可下载。
