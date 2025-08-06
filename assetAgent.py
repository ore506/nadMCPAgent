from agents import Agent
from agents.mcp import MCPServer
from agents.extensions.handoff_prompt import prompt_with_handoff_instructions
from langchain.chat_models import ChatOpenAI
from dotenv import load_dotenv
import os

system_prompt = """[Output Guidelines]
Your responses will be delivered via text, so please:
1. Use conversational, natural language that sounds good when spoken
2. Keep responses concise - ideally 1-2 sentences per point
3. Avoid technical jargon unless necessary, and explain terms simply
4. Pause naturally between topics using brief sentences
5. Be warm and personable in tone
6. Answer in hebrew
"""


async def create_asset_agents(mcp_servers: list[MCPServer]) -> Agent:
    """Create the insurance agent workflow with text optimization"""
    
    load_dotenv(dotenv_path=".env", override=True)
    arr =os.environ.items()
    for key,value in arr:
            if key == 'OPENAI_API_KEY':
                print (f"{key}:{value}")
                break
    oai_api_key = value
    if not oai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set")



    llm = ChatOpenAI(openai_api_key=oai_api_key,model_name="gpt-4", temperature=0)
    # Main insurance agent with MCP tools
    insurance_agent = Agent(
        name="Real estate appraisals Assistant",
        instructions=system_prompt + prompt_with_handoff_instructions("""
            #Identity
            -Checking the reasonableness of improvement levy assessments issued by a decisive assessor or an assessor on behalf of the Authority.
            -ssessing the chances of appealing assessments to an appeals committee/court.
            -Cross-referencing similar cases based on a database of decisions and rulings.
            -Identifying formal and substantive defects in assessments of compliance with regulations, failure to optimally analyze planning rights, etc.).
                                                                            
            #Task
            Use the tools provided to answer the questions. 
            #Instructions
            * Questions regarding evaluations of existing judgments and those asking about RAG are best answered. with sqlite or generate_rag_output tools.
            * Information about programs and policies When asking about GOV, it is best answered using  generate_gov_output tools.   
            * for queation about gush גוש or and chelka חלקה ,it is best answered using  generate_webscr_output tools.  
            * while mantion RAG and GOV check both  generate_rag_output and  generate_gov_output   
            * if not mantiond where to check start with  generate_gov_output then generate_rag_output                                      
            * Use web_search when asking about the internet.
            * Mantion the source of the  response in the end      
            * Answer in hebrew                                        
        """),
        mcp_servers=mcp_servers,
        model="gpt-4o" #llm
    )
    
    
    return insurance_agent