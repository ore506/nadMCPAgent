# curl -N http://127.0.0.1:8000/sse
#node --version
#npm install -g @lightcone/mcp-gateway

import asyncio
import nest_asyncio
import os
from setServerProcess import ServerProcess
from agents.mcp import MCPServerSse, MCPServerStdio
from assetAgent import create_asset_agents
from processVoice import continuous_nad_conversation
from agents import Agent, Runner
import numpy as np


async def main():
    """Main function to run the Nad assistant"""
    this_dir = os.path.dirname(os.path.abspath(__file__))  # Use robust path resolution
    server_file = os.path.join(this_dir, "search_server.py")

    async with ServerProcess(server_file):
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
                client_session_timeout_seconds=60,
                name="Customer Service Server"
            ) as sql_server:
                agent = await create_asset_agents([search_server, sql_server])
                try:
                 print("before continuous_nad_conversation")
                #             # Example customer service scenarios
                #     scenarios = [
                #         "what is your role?",
                #         "Check Information about Appraisals of existing rulings for tel aviv",
                #         "Check Information about plans and policies in tel aviv"
                #     ]

                #     for scenario in scenarios:
                #         result = await Runner.run(agent, scenario)
                #         print(f"🤖 Agent Response: {result.final_output}")
                 await continuous_nad_conversation(agent)
                except Exception as e:
                    print(f"\nError in text conversation: {e}")
                    raise

async def run():
    try:
        print("Starting main task")
        await main()
        print("Main task completed")
    except KeyboardInterrupt:
        print("\nShutting down gracefully...")
    except Exception as e:
        print(f"\nFatal error: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(run())