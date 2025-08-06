import os
import threading
from fastapi import FastAPI, APIRouter
from fastapi.responses import JSONResponse
import uvicorn
from bidi.algorithm import get_display
from mcp.server.fastmcp import FastMCP
from openai import OpenAI
from agents import set_tracing_export_api_key
from finTool import FinTool
from dotenv import load_dotenv
import random
from callServiceUrl import callServiceUrl
from resourceConf import RESOURCE_MAP
import json
import urllib.parse
import ast
from datetime import datetime
from webscr import Webscr

app = FastAPI()
router = APIRouter()
finToolInc = FinTool()
sessionid = random.randint(1, 1000000)


# Health endpoint
@router.get("/health")
def health_check():
    return JSONResponse(content={"status": "ok"})

app.include_router(router)

# Create MCP instance
mcp = FastMCP("Search Server", config_path="mcp.json")

#_vector_store_id = "vs_686e7b5429648191b609ecc81ac9f69a"

def clean_query(query, matched_key):
    # Remove the matched key from query, strip spaces
    return query.replace(matched_key, "").strip()

async def _run_rag(query: str) -> str:
    print("Get in _run_rag ")
    response = await finToolInc.raiseQuestion("../fin-files",query,'1')
    print("Out in _run_rag ")
    return response

async def _run_webscr(query: str) -> str:
    print("Get in _webscr ")
    i_gush = "6631"
    i_chelka = "215"
    url = "https://www.nadlan.gov.il/?view=kparcel_all&id=" + i_gush + "-" + i_chelka + "&page=deals"

    webinc =  Webscr(url)
    print("Get in _webscr 1 ")
    # Call webExe and store the returned data
    scraped_results = await webinc.webExe(max_pages_to_scrape=10)
    print("Out in _webscr ")
    return scraped_results


async def _run_gov(query: str) -> str:
    print("Get in _run_gov:",query)
    #resource_id = 'f65a0daf-f737-49c5-9424-d378d52104f5'
    # 1. זיהוי סוג הנתונים המתאימים ע"י חיפוש מילות מפתח בשאילתה (בעברית)
    # matched_key = next((key for key in RESOURCE_MAP if key in query), None)
    # if not matched_key:
    #     return "❌ לא נמצא resource מתאים לשאילתה. נסה להוסיף מילות מפתח כמו 'אתרי בנייה', 'דיור ציבורי', 'עסקים' וכו׳."

    # resource_id = RESOURCE_MAP[matched_key]

    filters = {}

    #filters1 =await finToolInc.extract_entities_from_query(query)
    #print("Filters1",filters1)
    # המרת הפילטרים ל־JSON מקודד ל־URL
    #encoded_filters = urllib.parse.quote_plus(str(filters1).replace("'", '"'))
    #encoded_filters = urllib.parse.quote_plus(json.dumps(filters, ensure_ascii=False))
    #print("++++++",encoded_filters)

    # 3. קריאה ל־API דרך המחלקה callServiceUrl
    preview=''
    allData=''

    data= await finToolInc.extract_prompt_from_query(query)
    print(type(data))   
    actual_list = ast.literal_eval(data)
    print(type(actual_list))
    print(actual_list)
    print ("extract_prompt_from_query Response:",actual_list)
    for resource_id, city, param,note in actual_list:
        print(f"Resource ID: {resource_id}")
        print(f"City: {city}")
        print(f"param: {param}")
        print(f"Note: {note}")

        try:
            encoded_filters= city
            #encoded_filters= clean_query(query,matched_key)
            #print ("clean_query:",encoded_filters)
            encoded_filters = urllib.parse.quote_plus(json.dumps(encoded_filters, ensure_ascii=False))
            service = callServiceUrl(resource_id, filters, encoded_filters)
            data = service.get_data()
            #print ('Data from URL:',data)
            # בדיקה ותמצות תוצאות
            records_count = len(data.get("result", {}).get("records", []))
            if records_count == 0:
                return f"❌ לא נמצאו תוצאות עבור '{query}'."
            
            # להצגת כמה שורות ראשונות (אופציונלי)
            preview = preview+"\n".join(
                ["Query to check:",note,"Data:"]+[str(record) for record in data["result"]["records"][:2]]
            )
            allData = allData+"\n".join(
                ["Query to check:",note,"Data:"]+[str(record) for record in data["result"]["records"]]
            )

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"{timestamp}.txt"
            with open("./searchhis/"+file_name, "w", encoding="utf-8") as f:
              f.write(allData)
            print("File- ",file_name,"created successfully.")
            
            print("preview:",preview)

        except Exception as e:
            return f"❌ שגיאה בשליפת נתונים: {str(e)}"
        
    print ("Out in _run_gov")
    return (
        f"{preview}"
    )


async def _summarize_rag_response(rag_output: str) -> str:
    response = client.responses.create(
        model="gpt-4.1-mini",
        tools=[{"type": "web_search_preview"}],
        input="Summarize the following text concisely:\n\n" + rag_output,
    )
    return response.output_text

async def _table_response(rag_output: str) -> str:
    response = client.responses.create(
        model="gpt-4.1-mini",
        tools=[{"type": "web_search_preview"}],
        input="Create table for following details:\n\n" + rag_output,
    )
    return response.output_text

@mcp.tool()
async def generate_gov_output(query: str) -> str:
    print("[debug-server] generate_gov_output: ", query)
    gov_output = await _run_gov(query)
    print(" in generate_gov_output after _run_gov"+ gov_output)
    return await _summarize_rag_response(gov_output)

@mcp.tool()
async def  generate_rag_output(query: str) -> str:
    print("[debug-server] generate_rag_output: ", query)
    rag_output = await _run_rag(query)
    print(" in generate_rag_output after _run_rag"+ rag_output)
    return await  _summarize_rag_response(rag_output)

@mcp.tool()
async def  generate_webscr_output(query: str) -> str:
    print("[debug-server] generate_webscr_output: ", query)
    webscr_output = await _run_webscr(query)
    print(" in generate_webscr_output after _run_rag"+ webscr_output)
    return await  _summarize_rag_response(webscr_output)

@mcp.tool()
async def run_web_search(query: str) -> str:
    print("[debug-server] run_web_search:", query)
    response = client.responses.create(
        model="gpt-4.1-mini",
        tools=[{"type": "web_search_preview"}],
        input=query,
    )
    return response.output_text

def index_documents(directory: str,vector):
    SUPPORTED_EXTENSIONS = {'.pdf', '.txt', '.md', '.docx', '.pptx', '.csv', '.rtf', '.html', '.xml'}
    files = [os.path.join(directory, f) for f in os.listdir(directory)]
    supported_files = [f for f in files if os.path.splitext(f)[1].lower() in SUPPORTED_EXTENSIONS]
    if vector=='':
        vector_store = client.vector_stores.create(name="Support FAQ")
    else:
        vector_store=client.vector_stores.retrieve(vector_store_id=vector)
        
    global _vector_store_id
    _vector_store_id = vector_store.id

    for file_path in supported_files:
        with open(file_path, "rb") as fp:
            client.vector_stores.files.upload_and_poll(
                vector_store_id=vector_store.id,
                file=fp
            )
        print(f"[debug-server] uploading file: {file_path}")


if __name__ == "__main__":
    load_dotenv(dotenv_path=".env", override=True)
    arr =os.environ.items()
    for key,value in arr:
            if key == 'OPENAI_API_KEY':
                print (f"{key}:{value}")
                break
    oai_api_key = value
    if not oai_api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set")

    set_tracing_export_api_key(oai_api_key)
    client = OpenAI(api_key=oai_api_key)

    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_dir = current_dir+'/shamai_doc/finetune'
    #index_documents(target_dir,'vs_686e7b5429648191b609ecc81ac9f69a')

    print("Running MCP")
    mcp.run(transport="sse")

