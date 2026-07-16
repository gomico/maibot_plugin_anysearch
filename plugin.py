"""AnySearch 实时搜索插件。"""

from __future__ import annotations

from typing import Any, List, Literal
from urllib.parse import urlparse

import httpx
import json

from maibot_sdk import Field, MaiBotPlugin, PluginConfigBase, Tool
from maibot_sdk.types import ToolParameterInfo, ToolParamType


ANYSEARCH_ENDPOINT = "https://api.anysearch.com/mcp"
CLIENT_HEADER = "maibot-plugin/0.2.0"


class AnySearchAPIError(ValueError):
    """AnySearch 返回的 JSON-RPC 错误。"""


class AnySearchConfigError(ValueError):
    """AnySearch 插件配置错误。"""


class PluginSectionConfig(PluginConfigBase):
    """插件基础配置。"""

    __ui_label__ = "插件"
    __ui_icon__ = "package"
    __ui_order__ = 0

    enabled: bool = Field(
        default=False,
        description="是否启用插件",
        json_schema_extra={"label": "启用插件"},
    )
    config_version: str = Field(
        default="0.2.0",
        description="配置版本号",
        json_schema_extra={"label": "配置版本"},
    )


class AnySearchConfig(PluginConfigBase):
    """AnySearch 请求配置。"""

    __ui_label__ = "AnySearch"
    __ui_icon__ = "search"
    __ui_order__ = 1

    api_key: str = Field(
        default="",
        description="AnySearch API Key（可选，留空使用匿名访问）",
        json_schema_extra={"label": "AnySearch API 密钥"},
    )
    timeout_seconds: int = Field(
        default=30,
        description="单次请求超时时间（秒）",
        json_schema_extra={"label": "请求超时（秒）"},
    )
    default_max_results: int = Field(
        default=5,
        description="搜索默认返回条数（1-10）",
        json_schema_extra={"label": "默认搜索结果数"},
    )
    proxy_mode: Literal["none", "system", "custom"] = Field(
        default="none",
        description="代理模式：不使用代理、使用系统代理或使用下方的 WebUI 代理",
        json_schema_extra={
            "label": "代理模式",
            "x-widget": "select",
            "options": [
                {"value": "none", "label": "不使用代理"},
                {"value": "system", "label": "使用系统代理"},
                {"value": "custom", "label": "使用 WebUI 配置的代理"},
            ],
        },
    )
    proxy_url: str = Field(
        default="",
        description="WebUI 代理地址，例如 http://127.0.0.1:7890；仅在自定义代理模式下生效",
        json_schema_extra={"label": "代理地址", "placeholder": "http://127.0.0.1:7890"},
    )


class AnySearchPluginConfig(PluginConfigBase):
    """AnySearch 插件配置。"""

    plugin: PluginSectionConfig = Field(default_factory=PluginSectionConfig)
    anysearch: AnySearchConfig = Field(default_factory=AnySearchConfig)


class AnySearchPlugin(MaiBotPlugin):
    """通过 AnySearch 为 LLM 提供实时搜索和网页提取能力。"""

    config_model = AnySearchPluginConfig

    async def on_load(self) -> None:
        """处理插件加载。"""

    async def on_unload(self) -> None:
        """处理插件卸载。"""

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        """配置更新后由 SDK 调用。"""

        del scope, config_data, version

    def _build_client_options(self) -> dict[str, Any]:
        """根据配置构造 httpx 客户端代理参数。"""

        config = self.config.anysearch
        if config.proxy_mode == "none":
            return {"trust_env": False}
        if config.proxy_mode == "system":
            return {"trust_env": True}
        if config.proxy_mode == "custom":
            proxy_url = config.proxy_url.strip()
            parsed_proxy = urlparse(proxy_url)
            if parsed_proxy.scheme not in {"http", "https", "socks5", "socks5h"} or not parsed_proxy.netloc:
                raise AnySearchConfigError("自定义代理模式需要有效的 http、https 或 socks5 代理地址。")
            return {"proxy": proxy_url, "trust_env": False}
        raise AnySearchConfigError(f"不支持的代理模式：{config.proxy_mode}")

    @staticmethod
    def _extract_text(payload: dict[str, Any]) -> str:
        """提取 JSON-RPC result 中的文本内容。"""

        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message") or "未知错误")
            raise AnySearchAPIError(f"AnySearch API 错误：{message}")

        result = payload.get("result")
        if not isinstance(result, dict):
            raise ValueError("AnySearch 返回缺少 result 字段")

        content = result.get("content")
        if isinstance(content, list):
            text_items = [
                str(item["text"])
                for item in content
                if isinstance(item, dict) and item.get("type") == "text" and item.get("text") is not None
            ]
            if text_items:
                return "\n".join(text_items)

        return json.dumps(result, ensure_ascii=False)

    async def _call_api(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """调用 AnySearch JSON-RPC 接口，并把失败转换为可读结果。"""

        config = self.config.anysearch
        if config.timeout_seconds <= 0:
            return "AnySearch 请求失败：超时时间必须大于 0 秒。"

        headers = {
            "Content-Type": "application/json",
            "X-Anysearch-Client": CLIENT_HEADER,
        }
        if config.api_key.strip():
            headers["Authorization"] = f"Bearer {config.api_key.strip()}"

        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }

        try:
            client_options = self._build_client_options()
            async with httpx.AsyncClient(timeout=config.timeout_seconds, **client_options) as client:
                response = await client.post(ANYSEARCH_ENDPOINT, json=payload, headers=headers)
                response.raise_for_status()
                response_payload = response.json()
            if not isinstance(response_payload, dict):
                return "AnySearch 返回数据无效：响应必须是 JSON 对象。"
            return self._extract_text(response_payload)
        except httpx.TimeoutException:
            return "AnySearch 请求超时，请稍后重试。"
        except httpx.HTTPStatusError as exc:
            return f"AnySearch HTTP 请求失败：状态码 {exc.response.status_code}。"
        except httpx.RequestError as exc:
            return f"AnySearch 网络请求失败：{exc}"
        except AnySearchConfigError as exc:
            return f"AnySearch 配置错误：{exc}"
        except AnySearchAPIError as exc:
            return str(exc)
        except (TypeError, ValueError) as exc:
            return f"AnySearch 返回数据无效：{exc}"

    def _check_enabled(self) -> str | None:
        """返回插件不可用原因；插件可用时返回 None。"""

        if not self.config.plugin.enabled:
            return "AnySearch 插件未启用，请先在插件配置中启用。"
        return None

    @Tool(
        "anysearch_search",
        description="使用 AnySearch 搜索实时网页信息。需要最新新闻、资料、事实核查或联网查询时调用。",
        parameters=[
            ToolParameterInfo(
                name="query",
                param_type=ToolParamType.STRING,
                description="要搜索的问题或关键词",
                required=True,
            ),
            ToolParameterInfo(
                name="max_results",
                param_type=ToolParamType.INTEGER,
                description="返回结果数量，范围 1-10；不填使用插件默认值",
                required=False,
            ),
        ],
    )
    async def handle_search(self, query: str = "", max_results: int = 0, **kwargs: Any) -> str:
        """搜索实时网页信息。"""

        del kwargs

        disabled_message = self._check_enabled()
        if disabled_message:
            return disabled_message

        if not isinstance(query, str):
            return "AnySearch 搜索失败：query 必须是字符串。"
        query = query.strip()
        if not query:
            return "AnySearch 搜索失败：搜索内容不能为空。"

        if not isinstance(max_results, int) or isinstance(max_results, bool):
            return "AnySearch 搜索失败：max_results 必须是整数。"
        result_count = max_results or self.config.anysearch.default_max_results
        if not 1 <= result_count <= 10:
            return "AnySearch 搜索失败：max_results 必须是 1 到 10 之间的整数。"

        return await self._call_api("search", {"query": query, "max_results": result_count})

    @Tool(
        "anysearch_batch_search",
        description="并行搜索多个实时网页问题。适合需要同时查询多个独立问题时调用。",
        parameters=[
            ToolParameterInfo(
                name="queries",
                param_type=ToolParamType.ARRAY,
                items_schema={"type": "string"},
                description="要并行搜索的问题列表，1-5 个，每项都是一个问题或关键词",
                required=True,
            ),
            ToolParameterInfo(
                name="max_results",
                param_type=ToolParamType.INTEGER,
                description="每个问题返回结果数量，范围 1-10；不填使用插件默认值",
                required=False,
            ),
        ],
    )
    async def handle_batch_search(self, queries: List[str] | None = None, max_results: int = 0, **kwargs: Any) -> str:
        """并行搜索多个实时网页问题。"""

        del kwargs

        disabled_message = self._check_enabled()
        if disabled_message:
            return disabled_message

        if not isinstance(queries, list) or not 1 <= len(queries) <= 5:
            return "AnySearch 批量搜索失败：queries 必须包含 1 到 5 个问题。"

        normalized_queries: List[str] = []
        for query in queries:
            if not isinstance(query, str) or not query.strip():
                return "AnySearch 批量搜索失败：queries 中每一项都必须是非空字符串。"
            normalized_queries.append(query.strip())

        if not isinstance(max_results, int) or isinstance(max_results, bool):
            return "AnySearch 批量搜索失败：max_results 必须是整数。"
        result_count = max_results or self.config.anysearch.default_max_results
        if not 1 <= result_count <= 10:
            return "AnySearch 批量搜索失败：max_results 必须是 1 到 10 之间的整数。"

        return await self._call_api(
            "batch_search",
            {"queries": [{"query": query, "max_results": result_count} for query in normalized_queries]},
        )

    @Tool(
        "anysearch_extract",
        description="提取指定网页的完整 Markdown 内容。需要阅读链接正文、文档或网页详情时调用。",
        parameters=[
            ToolParameterInfo(
                name="url",
                param_type=ToolParamType.STRING,
                description="要提取内容的 http 或 https 网页地址",
                required=True,
            ),
        ],
    )
    async def handle_extract(self, url: str = "", **kwargs: Any) -> str:
        """提取网页正文。"""

        del kwargs

        disabled_message = self._check_enabled()
        if disabled_message:
            return disabled_message

        if not isinstance(url, str):
            return "AnySearch 提取失败：url 必须是字符串。"
        url = url.strip()
        parsed_url = urlparse(url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            return "AnySearch 提取失败：url 必须是有效的 http 或 https 地址。"

        return await self._call_api("extract", {"url": url})


def create_plugin() -> AnySearchPlugin:
    """创建 AnySearch 插件实例。"""

    return AnySearchPlugin()
