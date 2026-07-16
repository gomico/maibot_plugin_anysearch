# AnySearch 实时搜索插件

为 MaiBot 提供 AnySearch 实时网页搜索、批量搜索和 URL 内容提取能力。插件通过 LLM Tool 自动触发，不会直接向聊天流发送原始结果。

## 配置

在 MaiBot WebUI 中启用插件。API Key 可选：

- 留空：使用 AnySearch 匿名访问，限额较低。
- 填写 API Key：获得更高的请求限额。

API Key 可在 [AnySearch API 控制台](https://anysearch.com/console/api-keys) 创建。

## 提供的工具

- `anysearch_search`：搜索实时网页信息，支持 `query` 和 `max_results`（1-10）。
- `anysearch_batch_search`：并行搜索 1-5 个问题，支持每个问题的 `max_results`（1-10）。
- `anysearch_extract`：提取 `http` 或 `https` URL 的完整 Markdown 内容。

当前版本暂不提供 AnySearch 的垂直搜索和域名发现功能。

## 依赖

- `httpx >= 0.26.0`
- MaiBot SDK `>= 2.7.0`
