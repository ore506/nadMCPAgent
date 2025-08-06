import os
from assetAgent import create_asset_agents
from processVoice import continuous_nad_conversation
from agents.mcp import  MCPServerSse, MCPServerStdio

async def main():
    """Main function to run the Asset assistant"""
    this_dir=os.getcwd()
    #this_dir = os.path.dirname(os.path.abspath(__file__))
    server_file= os.path.join(this_dir, "search_server.py")
    #server_file = os.path.join(this_dir, "search_server.py")

    async with ServerProcess(server_file):
        # Initialize MCP servers
        async with MCPServerSse(
            name="SSE Python Server",
            params={
                "url": "http://localhost:8000/sse",
                "timeout": 60.0,
            },
            client_session_timeout_seconds=60.0,
        ) as search_server:
            async with MCPServerStdio(
                cache_tools_list=True,
                params={"command": "uvx", "args": ["mcp-server-sqlite", "--db-path", "./database.db"]},
            ) as sql_server:
                # Create insurance agent with MCP tools
                agent = await create_asset_agents([search_server, sql_server])
                
                # Run the voice assistant
                try:
                    await continuous_nad_conversation(agent)
                except Exception as e:
                    print(f"\nError in Asset conversation: {e}")
                    raise