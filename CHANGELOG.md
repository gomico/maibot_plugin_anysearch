# Changelog

## [0.2.0] - 2026-07-16

### 用户感知功能

- 新增不使用代理、使用系统代理、使用 WebUI 代理三种代理模式。

### 开发侧

- 使用 httpx 的 `trust_env` 和 `proxy` 参数隔离三种代理行为。

## [0.1.0] - 2026-07-16

### 用户感知功能

- 新增 AnySearch 实时网页搜索 Tool。
- 新增 AnySearch 批量搜索 Tool。
- 新增 URL 内容提取 Tool。

### 开发侧

- 使用 AnySearch JSON-RPC 2.0 接口，不复制外部 skill 的 CLI 实现。
- 增加 WebUI 配置、超时控制和请求错误提示。
