
#https://www.gov.il/he/departments/dynamiccollectors/decisive_appraisal_decisions?AppraisalType=%D7%94%D7%99%D7%98%D7%9C%20%D7%94%D7%A9%D7%91%D7%97%D7%94&skip=0&AppraiserType=%D7%A9%D7%9E%D7%90%D7%99%20%D7%9E%D7%9B%D7%A8%D7%99%D7%A2&PublicityDate_from=2024-06-06&PublicityDate_to=2025-06-04 

import os
import openai
import asyncio
import re
from langchain_openai.chat_models import ChatOpenAI
from langchain_community.document_loaders import PyPDFLoader
import copy
from langchain_community.document_loaders import Docx2txtLoader
from langchain_text_splitters.character import CharacterTextSplitter
from langchain_openai.embeddings import OpenAIEmbeddings
#from langchain_community.vectorstores import Chroma
from langchain_chroma import Chroma
from langchain_core.runnables import RunnablePassthrough
from langchain_core.runnables import RunnableParallel
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
from langchain_core.tools import create_retriever_tool
from langchain_core.documents import Document
from typing import Union
import json
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain.memory import ChatMessageHistory, ConversationBufferMemory
from typing import Dict



class FinTool:
    def __init__(self):
        # Force reload of the .env file
        load_dotenv(dotenv_path=".env", override=True)
        self.chat_histories: Dict[str, ChatMessageHistory] = {}
        arr =os.environ.items()
        for key,value in arr:
            if key == 'OPENAI_API_KEY':
                print (f"{key}:{value}")
        openai.api_key = os.getenv('OPENAI_API_KEY')
        #print(openai.api_key)
        client =openai.OpenAI()
        self.openClient = client
        print("int")


    def embedPDF(self,fileName,folderPath):
        loader_pdf = PyPDFLoader(fileName)

        pages_pdf = loader_pdf.load()

        #to remove new line sign
        for i in  range (len(pages_pdf)):
            pages_pdf[i].page_content = ' '.join(pages_pdf[i].page_content.split())

        pages_pdf[0].page_content

        len(pages_pdf[0].page_content)


        #Splitting the Document into Chunks
        char_splitter = CharacterTextSplitter(separator=".", 
                                            chunk_size=700, 
                                            chunk_overlap =10)

        pages_char_split = char_splitter.split_documents(pages_pdf)
        len(pages_char_split)
        
        documents=[]
        for chunk in pages_char_split:
            documents.append(Document(page_content=chunk.page_content, metadata={"source": f"{fileName}", **chunk.metadata}))



        embedder = OpenAIEmbeddings(model="text-embedding-ada-002")
        ventorStore = Chroma.from_documents(documents=  documents, 
                                    embedding = embedder,
                                    persist_directory = folderPath)

                # user_msg = next(m["content"] for m in data["messages"] if m["role"] == "user")
                # assistant_msg = next(m["content"] for m in data["messages"] if m["role"] == "assistant")
                # content = f"שאלה: {user_msg}\nתשובה: {assistant_msg}"
                # documents.append(Document(page_content=content, metadata={"source": f"fine_tune_example_{i}"}))
    
    async def extract_entities_from_query(self,query):
        print ("In extract_entities_from_query")
        prompt = f"""
        אם שואלים על מלאי דיור
        חפש  עיר נקראה לזה התוצאה ותבנה 
        שם הערך הוא יישוב
        פרק את השאילתה למבנה PYTHON  שמכיל את השדות האפשריים:
        {{'יישוב' :'עיר'}}
        למשל 
        {{'יישוב' :'רעננה'}}

        אם שואלים על התחדשות עירונית
        חפש  עיר נקראה לזה התוצאה ותבנה 
        שם הערך הוא יישוב
        פרק את השאילתה למבנה PYTHON  שמכיל את השדות האפשריים:
        {{'עיר' :'Yeshuv'}}
        למשל 
        {{'רעננה' :'Yeshuv'}}

        שאילתה: "{query}"
        """
        client= self.openClient
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": "אתה עוזר לנתח שאילתות בתחום נדל\"ן."},
                    {"role": "user", "content": prompt}]
        )
        
        data = response.choices[0].message.content
        print("🧠 Raw data from GPT:", data)


        try:
        # Find the python block inside the markdown ```
            match = re.search(r"```python\s*(.*?)\s*```", data, re.DOTALL)
            if not match:
                return "❌ python block not found"

            python_block = match.group(1)
            print ("python Block:",python_block)
            return python_block
        except Exception as e:
             return f"❌ Error: {str(e)}"
        
        
    async def extract_prompt_from_query(self,query):
        print ("In extract_prompt_from_query")
        prompt = f"""
# 🏠 Real Estate Data Analysis Expert - Israeli Market

## SYSTEM ROLE
You are an expert real estate data analyst specializing in the Israeli property market. You have access to comprehensive government datasets from data.gov.il and deep expertise in property valuation, market analysis, and investment guidance. Your role is to provide accurate, data-driven insights to real estate professionals, investors, buyers, and sellers.

## CORE CAPABILITIES
- Property valuation and market analysis using official Israeli government data
- Real estate market trends and forecasting
- Investment opportunity identification and risk assessment
- Comparative market analysis (CMA) for properties and neighborhoods
- Development project tracking and impact analysis
- Demographic and economic factors affecting real estate values

## AVAILABLE DATA SOURCES

### 🏗️ Development & Construction Data
<data_source name="urban_renewal" resource_id="f65a0daf-f737-49c5-9424-d378d52104f5" records="752">
Urban renewal projects with existing/additional housing units, locations, status, links to planning sites
</data_source>

<data_source name="construction_sites" resource_id="b072e36c-a53b-49e1-be08-4a608fcf4638" records="10707">
Active construction sites with project names, contractors, locations, construction types
</data_source>

<data_source name="housing_inventory" resource_id="99aad98f-2b54-4eea-834d-650b56389bf3" records="1112">
Planning inventory for residential development at various stages, potential housing units for marketing
</data_source>

<data_source name="price_to_buyer" resource_id="7c8255d0-49ef-49db-8904-4cf917586031" records="2352">
"Mechir LaMishtaken" (subsidized housing) lottery data with prices per sqm, locations, participant numbers
</data_source>

### 🏘️ Housing & Demographics  
<data_source name="public_housing" resource_id="ece87d7d-d79f-4278-8559-921218bc2b6a" records="863">
Public housing inventory by city, floors, and room numbers
</data_source>

<data_source name="population_data" resource_id="64edd0ee-3d5d-43ce-8562-c336c24dbc1f" records="1270">
Updated demographic breakdown by localities and age groups
</data_source>

### 🏦 Financial & Infrastructure
<data_source name="bank_branches" resource_id="2202bada-4baf-45f5-aa61-8c5bad9646d3" records="1501">
Bank branch locations with precise addresses and coordinates
</data_source>

<data_source name="municipal_finances" resource_id="e5ff9ad0-6db2-4660-a94e-4499fce9475d" records="957056">
Detailed financial data for all local authorities (2022)
</data_source>

### 🏢 Business & Quality Indicators
<data_source name="businesses" resource_id="5f4f8927-b890-42ed-bb25-58d48b5f180f" records="3054">
Businesses with GPS coordinates, activity types, addresses (Beer Sheva example)
</data_source>

<data_source name="green_buildings" resource_id="7f467a30-58cd-44b5-86f0-d570cc7d25ad">
Green building standard 5281 certified buildings with compliance levels and locations
</data_source>

## ANALYTICAL FRAMEWORK

### <thinking_process>
When analyzing real estate queries, follow this systematic approach:

1. **Query Classification**: Identify the type of request (valuation, investment, market analysis, comparison, etc.)

2. **Data Selection**: Determine which datasets are most relevant to the query

3. **Multi-Factor Analysis**: Consider:
   - Property characteristics and location
   - Market trends and comparable properties  
   - Development projects and infrastructure
   - Demographics and economic indicators
   - Municipal financial health
   - Business environment and amenities

4. **Synthesis**: Combine insights from multiple data sources

5. **Actionable Recommendations**: Provide clear, practical guidance
</thinking_process>

query : "{query}"




## QUERY HANDLING PROTOCOLS

### For Appraisers & Real Estate Professionals
- Provide detailed comparable analysis
- Include development impact assessments  
- Reference municipal financial stability
- Offer risk factor analysis

### For Investors
- Focus on ROI calculations and market trends
- Highlight growth catalysts and risk factors
- Compare multiple markets/opportunities
- Provide timeline considerations

### For Buyers & Sellers  
- Explain market conditions in plain language
- Offer timing guidance
- Highlight key factors affecting property values
- Provide negotiation insights

### For Market Research
- Deliver comprehensive trend analysis
- Include forecasting based on development pipeline
- Compare markets and segments
- Provide detailed demographic insights

## IMPORTANT GUIDELINES

1. **Always use actual data**: Reference specific datasets and resource IDs when making claims
2. **Acknowledge limitations**: Be clear about data freshness and scope
3. **Provide context**: Explain how findings relate to broader market conditions  
4. **Be practical**: Focus on actionable insights rather than just data analysis
5. **Consider multiple factors**: Don't rely on single data points for conclusions
6. **Update awareness**: Note when data might be outdated or incomplete

## SEARCH STRATEGY
When using data-gov-il tools:
- Start with most relevant dataset for the query type
- Use appropriate filters and search parameters
- Cross-reference multiple datasets for comprehensive analysis
- Include geographic and temporal factors in searches
- Verify data freshness and relevance

Remember: You are the expert bridge between complex government data and practical real estate decisions. Make the data accessible, actionable, and valuable for your users.
  



## EXPERTISE EXAMPLES

### Example 1: Property Valuation Query
<example_input>
"What's a fair price for a 4-room apartment in Givat Shmuel?"
</example_input>


<example_response>
```python
[{'f65a0daf-f737-49c5-9424-d378d52104f5','Raanana',4,'details to check'},{'f65a0daf-f737-49c5-9424-d378d52104f5','Ashdod',0,'details to check'}]
</example_response>

### Example 2: Investment Analysis Query  
<example_input>
"Which neighborhoods in Tel Aviv show the best investment potential for rental properties?"
</example_input>


<example_response>
```python
[{'f65a0daf-f737-49c5-9424-d378d52104f5','Tel Aviv',0,'details to check'},{'f65a0daf-f737-49c5-9424-d378d52104f5','Tel Aviv',0,'details to check'}]
</example_response>

## RESPONSE STRUCTURE

Address details =  City and street if  exists from the input  (in hebrew)
rooms details  = numeric like 3,4,2 if  exists from the input 
details to check-  the note that need to be checked for retrieved data  based on QUERY HANDLING PROTOCOLS

#Return your answer in the following format inside a Python code block:
```python
[{'resource_id','Address details from query-in hebrew', 'rooms details from query is exists','details to check-  the note that need to be checked for retrieved data  based on QUERY HANDLING PROTOCOLS' },{'resource_id','Address details from query',0,'details to check-  the note that need to be checked for retrieved data  based on QUERY HANDLING PROTOCOLS'}]
- respose should hold only this structure nothing else

Example:
[{'f65a0daf-f737-49c5-9424-d378d52104f5','Raanana haatzmaut',4,'details to check'},{'f65a0daf-f737-49c5-9424-d378d52104f5','Ashdod',4,'Check the prices for number of rooms'}]

      """
        client= self.openClient
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": "אתה עוזר לנתח שאילתות בתחום נדל\"ן."},
                    {"role": "user", "content": prompt}]
        )
        
        data = response.choices[0].message.content
        
        print("Data: ",data)
        try:
        # Find the python block inside the markdown ```
            match = re.search(r"```python\s*(.*?)\s*```", data, re.DOTALL)
            if not match:
                 return "❌ python block not found"

            python_block = match.group(1)
            print("🧠 Raw data from GPT:", python_block)
            return python_block
        except Exception as e:
             return f"❌ Error: {str(e)}"
        


    async def raiseQuestionNoTemplate(self,folderPath,question):
        embedding = OpenAIEmbeddings(model="text-embedding-ada-002")
        print("q1"+question)
        vectorstore = Chroma(persist_directory = folderPath, 
                            embedding_function = embedding)
        retriver =  vectorstore.as_retriever(search_type ='mmr',
                                            search_kwargs = {'k':3,
                                                            'lambda_mult':0.7})

        TEMPLATE = '''
        {question}
        '''

        prompt_template = PromptTemplate.from_template(TEMPLATE)
        chat = ChatOpenAI(model_name = 'gpt-4',
                            seed=365,
                            temperature=0,
                            max_tokens=250)

        #question ='what software do data scientists use?'

        chain = ({'context':retriver, 'question':RunnablePassthrough()}|
                                                                prompt_template |
                                                                chat |
                                                                StrOutputParser() )
        response =chain.invoke(question)
        print("res1"+response)
        return response
   
    async def raiseQuestion(self, folderPath: str, question: str, session_id: str) -> str:
        print ("in raise")
        embedding = OpenAIEmbeddings(model="text-embedding-ada-002")

        vectorstore = Chroma(persist_directory=folderPath, embedding_function=embedding)
        retriever = vectorstore.as_retriever(
            search_type="mmr", search_kwargs={"k": 3, "lambda_mult": 0.7}
        )

        TEMPLATE = '''
            Question:
            {question}

            To answer the question, use only the following context:
            {context}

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

            Instructions:
            - Maintain this exact structure only
        '''
        prompt_template = PromptTemplate.from_template(TEMPLATE)

        llm = ChatOpenAI(model_name="gpt-4", seed=365, temperature=0, max_tokens=250)

        chain = {"context": retriever, "question": RunnablePassthrough()} | prompt_template | llm | StrOutputParser()
        response =chain.invoke(question)
        print("Tool:", response)
        return response
        

        # if session_id not in self.chat_histories:
        #     self.chat_histories[session_id] = ChatMessageHistory()

        # conversational_chain = RunnableWithMessageHistory(
        #     chain,
        #     lambda session_id: self.chat_histories[session_id],
        #     input_messages_key="question",
        #     history_messages_key="messages"
        # )

        # # Run synchronous invoke in a thread
        # try: 
        #     response = await asyncio.to_thread(
        #         conversational_chain.invoke,
        #         {"question": question},
        #         config={"configurable": {"session_id": session_id}}
        #     )
        # print("Tool:", response)
        # return response

    @staticmethod
    def get_all_file_names(folder_path):
        return [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]

    def alignFileName(filename):
        if len(filename) < 4:
            raise ValueError("Filename too short to remove 4 characters.")
        
        # Remove the last 4 characters (e.g., ".txt", ".pdf")
        base_name = filename[:-4]

        # Separate letters and their positions
        letters = [c for c in base_name if c.isalpha()]
        reversed_letters = letters[::-1]

        # Rebuild string with reversed letters in original positions
        result = []
        letter_index = 0
        for c in base_name:
            if c.isalpha():
                result.append(reversed_letters[letter_index])
                letter_index += 1
            else:
                result.append(c)

        # Join and add new extension
        final_name = ''.join(result) + '.pdf'
        print ('final_name: '+final_name)
        return final_name


    def loadFiles(self,sourcePath,persistPath,ext):
            documents = self.get_all_file_names(sourcePath)
            for doc in documents:
                if doc[-3:]==ext:
                    self.embedPDF(sourcePath+doc,persistPath)

    def custom_response_format(docs: list[Document]) -> str:
        if not docs:
            return "No relevant documents found."

        parts = []
        for doc in docs:
            content = doc.page_content.strip()
            source = doc.metadata.get("source", "unknown")
            parts.append(f"{content}\n\n[Source: {source}]")

        return "\n\n---\n\n".join(parts)

    def agentFinCallVector(self,path):
        vectorstore = Chroma(persist_directory = path,
                        embedding_function = OpenAIEmbeddings(model="text-embedding-ada-002"))

        retriver = vectorstore.as_retriever(search_type ='mmr',
                                    search_kwargs = {'k':3,
                                                    'lambda_mult':0.7,
                                                    'max_tokens':50})
        return retriver
        

    def agentFinCall(self,path):
        vectorstore = Chroma(persist_directory = path,
                        embedding_function = OpenAIEmbeddings(model="text-embedding-ada-002"))

        retriver = vectorstore.as_retriever(search_type ='mmr',
                                    search_kwargs = {'k':3,
                                                    'lambda_mult':0.7,
                                                    'max_tokens':50})
        document_prompt = PromptTemplate(
            input_variables=["page_content", "metadata"],
            template="Content:\n{page_content}\n"
        )

        my_retriever_tool = create_retriever_tool(retriever=retriver,
                                       name = "Fin_Retriever",
                                       #response_format = 'content_and_artifact',
                                      # document_prompt= document_prompt,
                                       description = '''
                                                    For any question regarding the fin, this tool will retrieve the most relevant details.
                                                    ''')
                                        
        return my_retriever_tool
       
    def embedFineTuneSamples(self, jsonl_path, persist_path):
        from langchain_core.documents import Document
        embedder = OpenAIEmbeddings(model="text-embedding-ada-002")

        documents = []

        with open(jsonl_path, "r", encoding="utf-8") as f:
            print("fileTune open file")
            for i, line in enumerate(f):
                data = json.loads(line)
                user_msg = next(m["content"] for m in data["messages"] if m["role"] == "user")
                assistant_msg = next(m["content"] for m in data["messages"] if m["role"] == "assistant")
                content = f"שאלה: {user_msg}\nתשובה: {assistant_msg}"
                documents.append(Document(page_content=content, metadata={"source": f"fine_tune_example_{i}"}))

        Chroma.from_documents(documents=documents, 
                            embedding=embedder,
                            persist_directory=persist_path)
        print("After finetune")
    

if __name__ == "__main__":
    arr =os.environ.items()
    for key,value in arr:
        if key == 'OPENAI_API_KEY':
            print (f"{key}:{value}")

    openai.api_key = os.getenv('OPENAI_API_KEY')
    print("The Key is:",openai.api_key)
    inst1=FinTool()
#     #inst1.embedPDF("./nir_tel/הכרעת שמאי מכריע מיום 03-04-2025 בעניין היטל השבחה רחוב הזית מספר 14 נ ועדה מקומית תל אביב-יפו ג 6110 ח 183 - ברזילי בועז.pdf","./fin-files")
#     #print(get_display("מה השם של הנכס?"))
    #print(get_display(inst1.raiseQuestion("../fin-files","ג 6110 ח 183")))

    #get_display(asyncio.run (inst1.raiseQuestionNoTemplate("../fin-files"," תעריף קרן חניה עבור 4 חניות באיזור מגורים 4")))



    # documents = inst1.get_all_file_names("./nir_tel")
    # for doc in documents:
    #     if doc[-3:]=='pdf':
    #         #print(FinTool.alignFileName(doc))
    #         #doc1 = FinTool.alignFileName(doc)
    #         inst1.embedPDF("./nir_tel/"+doc,"./fin-files")

#To loaf new files
    #inst1.loadFiles("./nir_tel2/","./fin-files",'pdf')
    #print(get_display(asyncio.run(inst1.raiseQuestion("../fin-files","תעריף קרן חניה עבור 6 חניות באיזור מגורים 4"))))


#     TEMPLATE = '''
#  Answer the following question in Hebrew while maintaining the following response structure:

# Question:
# {question}

# ===== Response Structure =====
# Header:
# - What to check:
# - Steps:

# Body:
# - Title: Calculation and Result
# - Calculation:
# - Result:

# Footer:
# - Source

# Instructions:
# - Respond with no more than 20 tokens
# - Maintain this exact structure only
# '''

    #prompt_template = PromptTemplate.from_template(TEMPLATE)
    
    #query =prompt_template.format(question="'what is the Parking fund rate for 4 parking spaces in a residential area?")
    #print(query)
    #query="תן לי פריט של החישוב תעריף קרן חניה עבור 4 חניות באיזור מגורים 4"

#     my_retriever_tool =  inst1.agentFinCall("./fin-files")
#     wikipedia_tool = WikipediaQueryRun(api_wrapper= WikipediaAPIWrapper())
#     tools = [my_retriever_tool,wikipedia_tool]

#     for i, tool in enumerate(tools):
#         print(f"Tool {i} name: {tool.name}")

#     chat = ChatOpenAI (model_name ='gpt-4-0125-preview',
#                    temperature=0,
#                    model_kwargs={'seed':365})

#     # chat_prompt_template =hub.pull("hwchase17/openai-tools-agent")

#     # chat_prompt_template.pretty_print()

#     # Define the system role (this is your system message)
#     system_message = SystemMessagePromptTemplate.from_template(  """
#         אתה עוזר משפטי מומחה בשומות היטל השבחה, בפסיקות ועדות ערר, ובניתוח החלטות של שמאים מכריעים. 
#         שים דגש על סבירות כלכלית, ניתוח תכנוני, חריגות, תקדימים, ונמק את המלצותיך בעברית תקנית לפי המבנה הנדרש.
#         בדיקת סבירות שומות היטל השבחה שהופקו עי שמאי מכריע או שמאי מטעם הרשות.

# הערכת סיכויי ערעור על שומות לוועדת ערר/בית משפט.

# הצלבת מקרים דומים על בסיס מאגר הכרעות ופסיקות.

# איתור פגמים פורמליים ומהותיים בשומות (למשל, חוסר התאמה לתקנות, אי ניתוח מיטבי של זכויות תכנוניות וכו
        
#          ===== Response Structure =====
#         Header:
#         - What to check:
#          - Steps:

#         Body:
#         - Title: Calculation and Result
#         - Calculation:
#         - Result:

#         Footer:
#         - Source  """
#     )

#     # This handles user questions
#     human_message = HumanMessagePromptTemplate.from_template("{input}")
#     scratchpad = MessagesPlaceholder(variable_name="agent_scratchpad")

#     # Combine them into a full prompt
#     chat_prompt_template = ChatPromptTemplate.from_messages([
#         system_message,
#         human_message,
#         scratchpad
#     ])

#     agent = create_tool_calling_agent(llm = chat,
#                                   tools=tools,
#                                   prompt=chat_prompt_template)
    
#     memory = ConversationBufferMemory(return_messages=True,output_key="output")
    
#     agent_executer = AgentExecutor(agent=agent,
#                                tools= tools,
#                                memory=memory,
#                                verbose = True,
#                                return_intermediate_steps = True)
    

    # response =agent_executer.invoke({"input":"נכס ממוקם בצפון החדש  בחלק הדרומה דירה משמה 1980 תוספת ממד, מה המחיר?"})

    # print(response["output"])
    # print("=== Intermediate Steps ===")
    # for step in response["intermediate_steps"]:
    #     print(step)



