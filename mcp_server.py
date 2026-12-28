from mcp.server import MCPServer

from app.db_search import search_db

mcp = MCPServer("policy-assistant")


@mcp.tool()
def search_policies(query: str) -> str:
    """Search the company policy documents (vacation, remote work, IT security).
    Returns the most relevant policy rules with their source file names."""
    results = search_db(query)
    text = ""
    for r in results:
        text += "[" + r["source"] + "] " + r["text"] + "\n"
    return text


if __name__ == "__main__":
    mcp.run()