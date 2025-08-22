from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
import pytesseract
import spacy
import os
import aiofiles
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationChain

# Load spaCy model
nlp = spacy.load("en_core_web_sm")

app = FastAPI()

# Setup Jinja2 templates folder
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DOCUMENTS = {}
WORKSPACES = ["home", "school", "personal", "Organization"]

# Gemini API key (replace with your actual API key)
API_KEY = "AIzaSyA3KYx56B4mxYX6BfIiabkJK7Psehup6Mw"

# Create LLM and memory dict per workspace
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=API_KEY,
    temperature=0.7
)

# Memory for each workspace to keep conversation history
workspace_memory = {ws: ConversationBufferMemory() for ws in WORKSPACES}

# Chains for each workspace
workspace_chains = {
    ws: ConversationChain(llm=llm, memory=workspace_memory[ws])
    for ws in WORKSPACES
}

class ChatRequest(BaseModel):
    workspace: str
    query: str

@app.get("/", response_class=HTMLResponse)
async def get_form(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "workspaces": WORKSPACES})

@app.post("/chat/", response_class=HTMLResponse)
async def chat_form(request: Request, workspace: str = Form(...), query: str = Form(...)):
    if workspace not in WORKSPACES:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "workspaces": WORKSPACES,
            "error": "Invalid workspace selected",
        })

    # Combine all texts from the workspace documents
    texts = [v["text"] for v in DOCUMENTS.values() if v["workspace"] == workspace]
    combined_text = "\n".join(texts)

    prompt_with_context = f"Documents:\n{combined_text}\n\nUser: {query}\nAssistant:"
    chain = workspace_chains[workspace]

    # Call the chain asynchronously
    response = await chain.arun(prompt_with_context)

    return templates.TemplateResponse("index.html", {
        "request": request,
        "workspaces": WORKSPACES,
        "answer": response,
        "workspace": workspace,
        "query": query,
    })

@app.post("/upload/")
async def upload_file(workspace: str = Form(...), file: UploadFile = File(...)):
    if workspace not in WORKSPACES:
        return JSONResponse(status_code=400, content={"message": "Invalid workspace"})

    save_dir = f"./uploads/{workspace}"
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, file.filename)

    async with aiofiles.open(file_path, 'wb') as out_file:
        content = await file.read()
        await out_file.write(content)

    text = ""
    try:
        text = pytesseract.image_to_string(file_path)
    except Exception:
        text = ""

    doc = nlp(text)
    dates = [ent.text for ent in doc.ents if ent.label_ == "DATE"]

    DOCUMENTS[file.filename] = {
        "workspace": workspace,
        "path": file_path,
        "text": text,
        "dates": dates,
    }

    return {"filename": file.filename, "dates": dates, "workspace": workspace}

@app.get("/workspaces/")
def get_workspaces():
    return {"workspaces": WORKSPACES}

@app.get("/documents/{workspace}")
def get_documents(workspace: str):
    docs = [v for k, v in DOCUMENTS.items() if v["workspace"] == workspace]
    return {"documents": docs}
