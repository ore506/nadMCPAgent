import asyncio
from agents import Agent, trace,Runner
from bidi.algorithm import get_display
from AgentWithInvoke import AgentWithInvoke
from utils.context import SimpleContext


async def continuous_nad_conversation(agent: Agent):
    """Run a continuous text conversation with automatic text detection"""
    
    print("💬 Asset Text Assistant Ready!")
    print("Type your message at any time. Type 'goodbye' to exit.")
    print("-" * 50)
    context = SimpleContext()
    while True:
        try:
            user_input = await asyncio.to_thread(input, "You: ") # Use asyncio.to_thread for blocking input
            
            if user_input.lower() == 'goodbye':
                print("\n👋 Goodbye!")
                break
            
            if not user_input.strip():
                print("Please enter a message.")
                continue
            context.add_user_input(user_input)

            print("🤔 Processing message...")
            
            # with trace(" Text Query"):
            #     print("DEBUG: model methods After →", dir(agent))
            #     history = context.get_history()
            #     prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history]) + f"\nuser: {user_input}"
            #     response= await Runner.run(agent, prompt)
            #     context.add_agent_output(response.final_output)
            #     print(f"💬 Assistant: {get_display(response.final_output)}")
            with trace(" Text Query"):
                print("DEBUG: model methods After →", dir(agent))
                prompt = f"\n user: {user_input}"
                response= await Runner.run(agent, prompt)
                print(f"💬 Assistant: {get_display(response.final_output)}")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ An error occurred: {e}")