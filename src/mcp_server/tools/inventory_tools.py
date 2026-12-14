from fastmcp import FastMCP, Context

GROUP_NAME = "inventory"


def register_inventory_tools(mcp: FastMCP):
    """注册库存管理分组的所有工具"""

    @mcp.tool(name=f"{GROUP_NAME}_query")
    async def query_inventory(
        ctx: Context, part_name: str = "", current: int = 1, size: int = 100,
    ) -> dict:
        """按物料名称分页查询实际库存，返回 records 中的 partId/currentQuantity/safetyStock/partDetail。

        同名物料需按 partId 核对。空结果表示未查到库存记录，不能当作零库存或库存充足。
        分页 total 字段可能不准确，应以 records 中的实际记录为准。
        """
        if current < 1 or not 1 <= size <= 100:
            raise ValueError("current 必须大于等于 1，size 必须在 1 到 100 之间")
        params = {"current": current, "size": size}
        if part_name:
            params["partName"] = part_name
        http_client = ctx.request_context.lifespan_context.get("http_client")
        response = await http_client.get("/inventory/page", params=params)
        response.raise_for_status()
        result = response.json()
        if result.get("code") != 200:
            raise ValueError(f"库存查询失败：{result.get('message')}（code={result.get('code')}）")
        return result.get("data") or {"records": []}

    @mcp.tool(name=f"{GROUP_NAME}_warning")
    async def list_inventory_warnings(ctx: Context) -> list:
        """
        查询库存预警列表。
        返回所有库存不足（当前库存低于安全库存）的物料及对应的零部件详情。
        未出现某物料不能证明库存充足；要查实际数量请使用 inventory_query。

        无需传参。
        """
        http_client = ctx.request_context.lifespan_context.get("http_client")

        try:
            response = await http_client.get("/inventory/warning")
            response.raise_for_status()
            result = response.json()

            if result.get("code") != 200:
                return [f"API error: code={result.get('code')}"]

            return result.get("data", [])
        except Exception as e:
            return [f'没有查询到任何信息，而且报错: {e}']
