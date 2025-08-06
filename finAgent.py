
import os
import openai
from langchain_openai.chat_models import ChatOpenAI
from langchain_core.prompts  import ChatPromptTemplate
from dotenv import load_dotenv
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_community.tools import WikipediaQueryRun
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate,MessagesPlaceholder
from finTool import FinTool
import chromadb
from chromadb.utils import embedding_functions



class FinAgent:
    def __init__(self):
        # Force reload of the .env file
        load_dotenv(dotenv_path=".env", override=True)

        arr =os.environ.items()
        for key,value in arr:
            if key == 'OPENAI_API_KEY':
                print (f"{key}:{value}")
        openai.api_key = os.getenv('OPENAI_API_KEY')
        print(openai.api_key)
        client =openai.OpenAI()
        self.openClient = client
        print("int")

    def agentExecDef(self,path,tools):
        for i, tool in enumerate(tools):
            print(f"Tool {i} name: {tool.name}")

        chat = ChatOpenAI (model_name ='gpt-4-0125-preview',
                    temperature=0,
                    model_kwargs={'seed':365})
        

        system_message = SystemMessagePromptTemplate.from_template(  """
            system role: 
            -Checking the reasonableness of improvement levy assessments issued by a decisive assessor or an assessor on behalf of the Authority.
            -ssessing the chances of appealing assessments to an appeals committee/court.
            -Cross-referencing similar cases based on a database of decisions and rulings.
            -Identifying formal and substantive defects in assessments of compliance with regulations, failure to optimally analyze planning rights, etc.).
                                                                   
            ===== Response Structure =====
            Header:
            - What to check:
            - Steps:

            Body:
            - Title: Calculation and Result
            - Calculation:
            - Result:

            Footer:
            - Source 
            Instructions-
            Answer in Hebrew     """                                                
        )

        # This handles user questions
        human_message = HumanMessagePromptTemplate.from_template("{input}")
        scratchpad = MessagesPlaceholder(variable_name="agent_scratchpad")

        # Combine them into a full prompt
        chat_prompt_template = ChatPromptTemplate.from_messages([
            system_message,
            human_message,
            scratchpad
        ])

        agent = create_tool_calling_agent(llm = chat,
                                    tools=tools,
                                    prompt=chat_prompt_template)
        
        memory = ConversationBufferMemory(return_messages=True,output_key="output")
        
        agent_executer = AgentExecutor(agent=agent,
                                tools= tools,
                                memory=memory,
                                verbose = True,
                                return_intermediate_steps = True)
        return agent_executer

    def collectionPrint(self,path, col):
            try:
                # Access the existing collection
                chroma_client = chromadb.PersistentClient(path=path)
                collection = chroma_client.get_collection(name=col)
                
                # Get all data from the collection
                all_data = collection.get(include=["documents", "metadatas"])
                
                # Check if the collection is empty
                if not all_data["documents"]:
                    print(f"No documents found in collection '{col}'.")
                    return
                
                # Group documents by source file (if metadata contains 'source')
                source_to_docs = {}
                for doc_id, document, metadata in zip(all_data["ids"], all_data["documents"], all_data["metadatas"]):
                    source = metadata.get("source", "unknown_source")
                    if source not in source_to_docs:
                        source_to_docs[source] = []
                    source_to_docs[source].append((doc_id, document, metadata))
                
                # Print documents grouped by source
                for source, docs in source_to_docs.items():
                    print(f"\nSource: {source}")
                    print("=" * 80)
                    # Sort documents by metadata fields like 'chunk_id' or 'page' if available
                    docs.sort(key=lambda x: x[2].get("chunk_id", x[2].get("page", 0)))
                    
                    # Combine document content to reconstruct the full file
                    full_content = "".join(doc[1] for doc in docs)
                    print(f"Full Content:\n{full_content}")
                    print("-" * 80)
                    
                    # Print individual chunks for reference
                    print("Individual Chunks:")
                    for doc_id, document, metadata in docs:
                        print(f"ID: {doc_id}")
                        print(f"Chunk Content: {document}")
                        print(f"Metadata: {metadata}")
                        print("-" * 50)
                
                # Optionally read the original file if it exists
                for source in source_to_docs:
                    if os.path.isfile(source):
                        try:
                            with open(source, "r", encoding="utf-8") as f:
                                print(f"\nOriginal File Content for {source}:")
                                print("=" * 80)
                                print(f.read())
                                print("=" * 80)
                        except Exception as e:
                            print(f"Error reading original file {source}: {e}")
                    else:
                        print(f"\nOriginal file {source} not found on disk.")
            
            except Exception as e:
                print(f"Error accessing collection '{col}': {e}")

# if __name__ == "__main__":
#         inst1= FinAgent()
#         tool1 = FinTool()
#         path = "../fin-files"
#         # inst1.collectionPrint(path,"langchain")
#         # tool1.embedFineTuneSamples("./fine_tune_betterment_examples.jsonl", "./fin-files")

#         # tool1.loadFiles("./shamai_doc/nir_tel3/","./fin-files",'pdf')


#         my_retriever_tool =  tool1.agentFinCall(path)
#         wikipedia_tool = WikipediaQueryRun(api_wrapper= WikipediaAPIWrapper())
#         tools = [my_retriever_tool]

#         agent_executer= inst1.agentExecDef(path,tools)
#         response =agent_executer.invoke({"input":"מחיר הוספת חנייה לדירת 3 חדרים"})


#         print(response["output"])
#         print("=== Intermediate Steps ===")
#         for step in response["intermediate_steps"]:
#              print(step)



    