# AgentWithInvoke.py
import asyncio
import inspect
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.runnables import Runnable
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, SystemMessage # Corrected import

class AgentWithInvoke:
    def __init__(self, base_agent):
        self.base_agent = base_agent
        self.model = base_agent.model

        try:
            sig_tools = inspect.signature(base_agent.get_all_tools)
            if len(sig_tools.parameters) == 0:
                self.tools = asyncio.run(base_agent.get_all_tools())
            else:
                self.tools = asyncio.run(base_agent.get_all_tools(run_context={}))
        except Exception as e:
            print(f"❌ Error running get_all_tools: {e}")
            self.tools = []

        # --- Prompt Construction Logic ---
        try:
            potential_prompt = None
            sig_prompt = inspect.signature(base_agent.get_prompt)
            if len(sig_prompt.parameters) == 0:
                potential_prompt = asyncio.run(base_agent.get_prompt())
            else:
                potential_prompt = asyncio.run(base_agent.get_prompt(run_context={}))

            if (isinstance(potential_prompt, ChatPromptTemplate) and
                'input' in potential_prompt.input_variables and
                'agent_scratchpad' in potential_prompt.input_variables):
                self.prompt = potential_prompt
            else:
                print("⚠️ Warning: Agent's get_prompt did not return a suitable prompt for tool calling. Using default.")
                self._construct_default_prompt(base_agent.instructions)
        except Exception as e:
            print(f"❌ Error obtaining or validating agent's get_prompt: {e}")
            print("⚠️ Falling back to default prompt construction.")
            self._construct_default_prompt(base_agent.instructions)

        if not hasattr(self, 'prompt') or self.prompt is None:
             self._construct_default_prompt(base_agent.instructions)

        self.runnable_agent = create_tool_calling_agent(self.model, self.tools, self.prompt)

        self.executor = AgentExecutor(
            agent=self.runnable_agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            return_intermediate_steps=True,
        )

    def _construct_default_prompt(self, instructions: str):
        self.prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=instructions),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            HumanMessage(content="{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])

    async def ask(self, prompt: str):
        print("🧠 Running agent with prompt:", prompt)
        response = await self.executor.ainvoke({"input": prompt, "chat_history": []})
        return response.get("output", response)

    async def ainvoke(self, input_dict: dict):
        if "chat_history" not in input_dict:
            input_dict["chat_history"] = []
        return await self.executor.ainvoke(input_dict)