# AnySearch 实时搜索插件

AnySearch 是一个面向 AI Agent 的实时信息检索服务，提供网页搜索、批量搜索、垂直领域搜索和网页正文提取能力。本插件将其中的搜索与网页提取能力接入 MaiBot，让麦麦可以在对话中按需获取最新网络信息。

插件通过 LLM Tool 自动触发，不会直接向聊天流发送原始结果。

## 配置

在 MaiBot WebUI 中启用插件。API Key 可选：

- 留空：使用 AnySearch 匿名访问，限额较低。
- 填写 API Key：获得更高的请求限额。

API Key 可在 [AnySearch API 控制台](https://anysearch.com/console/api-keys) 创建。

### 代理

在 WebUI 的代理模式中选择：

- `不使用代理`：忽略系统代理环境变量，直接请求 AnySearch。
- `使用系统代理`：使用 `HTTP_PROXY`、`HTTPS_PROXY` 等系统环境变量。
- `使用 WebUI 配置的代理`：使用代理地址字段中的 `http`、`https` 或 `socks5` 地址，并忽略系统代理。

## 提供的工具

- `anysearch_search`：搜索实时网页信息，支持 `query` 和 `max_results`（1-10）。
- `anysearch_batch_search`：并行搜索 1-5 个问题，支持每个问题的 `max_results`（1-10）。
- `anysearch_extract`：提取 `http` 或 `https` URL 的完整 Markdown 内容。

当前版本暂不提供 AnySearch 的垂直搜索和域名发现功能。

## 依赖

- `httpx >= 0.26.0`
- MaiBot SDK `>= 2.7.0`
