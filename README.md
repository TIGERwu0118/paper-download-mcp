# paper-download-mcp

通用论文获取器 MCP：按 DOI/UT 标识探测 provider、下载到短生命周期暂存区、核验 PDF、清理。**不**连接 PostgreSQL，**不**接收 project/output_dir/year/publisher/filename，**不**管理最终存储——这些是调用项目（如 HC 集成侧）的职责。

## 架构（2026-07-22 收敛）

```
MCP (通用获取器)                    HC 集成侧 (项目逻辑)
  health                              候选 SQL / 成员对账
  list_providers                      15 篇停止条件
  probe(identifier, hint?)            canonical NAS 落盘
  fetch(identifier, hint?) → artifact 资产表 / 尝试审计
  verify_artifact(id)                 download_status 状态机
  discard_artifact(id)
```

## 工具（6 个）

| 工具 | 说明 |
|---|---|
| `paper_download_health` | 版本/暂存目录/provider 可用性（不回显 key） |
| `paper_download_list_providers` | 列出 provider 及状态 |
| `paper_download_probe` | 探测 provider 能否获取某标识 |
| `paper_download_fetch` | 下载到暂存区，返回 artifact_id（不收 project/output_dir 等） |
| `paper_download_verify_artifact` | 核验暂存 PDF（存在/页数/哈希/大小） |
| `paper_download_discard_artifact` | 清理暂存 artifact |

`fetch` 返回：`artifact_id / temp_path / 来源 / 字节数 / SHA-256 / 页数 / 状态 / 失败分类`。

## Providers

| Provider | 状态 | 说明 |
|---|---|---|
| `fake` | ✅ | 测试用，合成 PDF，无网络 |
| `elsevier` | 占位 | Article Retrieval API；真实请求待 owner 授权 + key 文件 |

Elsevier key 只经 `PAPER_DOWNLOAD_ELSEVIER_API_KEY_FILE` 指向的 mode 0600 文件进入，不进工具参数/日志/消息。

## 安装与运行

```bash
# 固定解释器
/home/wst/miniconda3/envs/webgis-ocean/bin/python

cd paper-download-mcp
python -m pip install -e ".[dev]"

# 测试（无网络无 DB 无 secret）
python -m pytest tests -v

# 启动 MCP (stdio)
paper-download-mcp   # 或 python -m paper_download_mcp
```

## HC 集成侧

`/home/wst/projects/heat_environment_city/paper_download/hc_integration/`：候选 SQL、canonical 落盘策略、编排循环（待实现）、资产表/审计。
