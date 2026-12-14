from fastmcp import FastMCP, Context

# 分组名称
GROUP_NAME = "supplier"
def register_supplier_tools(mcp: FastMCP):
    """注册供应商分组的所有工具"""

    @mcp.tool(name=f"{GROUP_NAME}_get")
    async def get_supplier(supplier_id: int, ctx: Context) -> dict:
        """按 supplier_id 获取供应商详情。物料已有供应商 ID 时优先使用，不能把品牌当作供应商名称。"""
        http_client = ctx.request_context.lifespan_context.get("http_client")
        response = await http_client.get(f"/suppliers/get/{supplier_id}")
        response.raise_for_status()
        result = response.json()
        if result.get("code") != 200:
            raise ValueError(f"供应商查询失败：{result.get('message')}（code={result.get('code')}）")
        return result.get("data") or {}

    @mcp.tool(name=f"{GROUP_NAME}_query")
    async def query_suppliers(name: str, ctx: Context) -> list:
        """
        按名称模糊搜索供应商。

        Args:
            name: 供应商名称（模糊查询），必填
        """
        http_client = ctx.request_context.lifespan_context.get("http_client")

        try:
            response = await http_client.get("/suppliers/search", params={"name": name})
            response.raise_for_status()
            result = response.json()
            if result.get("code") != 200:
                return [f"API error: code={result.get('code')}"]
            return result.get("data", [])
        except Exception as e:
            return [f'没有查询到任何信息，而且报错: {e}']
