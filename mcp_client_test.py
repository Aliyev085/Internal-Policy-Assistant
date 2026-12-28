import asyncio
import sys

from mcp import Client, StdioServerParameters
from mcp.types import TextContent


async def main():
    server = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])

    async with Client(server) as client:
        tools = await client.list_tools()
        for t in tools.tools:
            print("Tool found:", t.name)

        result = await client.call_tool(
            "search_policies", {"query": "How many days can I work from home?"}
        )
        for block in result.content:
            if isinstance(block, TextContent):
                print(block.text)


asyncio.run(main())