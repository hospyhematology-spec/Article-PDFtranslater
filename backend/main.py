from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import json
import uuid
import asyncio
from models import Document, Status, ChunkStatus, TranslationStatus
from processor import PDFProcessor
from config_manager import Config

app = FastAPI(title="MedTranslate AI API")

# CORS 設定 (環境変数から取得)
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 保存先
DATA_DIR = os.getenv("DATA_DIR", "data") # Renderでは /tmp や永続ディスクを指定可能
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
OUTPUT_DIR = os.path.join(DATA_DIR, "outputs")
JOBS_DIR = os.path.join(DATA_DIR, "jobs")

for d in [UPLOAD_DIR, OUTPUT_DIR, JOBS_DIR]:
    os.makedirs(d, exist_ok=True)

def save_job(doc: Document):
    path = os.path.join(JOBS_DIR, f"{doc.document_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc.model_dump_json(indent=2))

def load_job(job_id: str) -> Document:
    path = os.path.join(JOBS_DIR, f"{job_id}.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return Document.model_validate_json(f.read())

@app.get("/")
@app.get("/health")
async def health_check():
    return {
        "status": "ok", 
        "mode": "production" if os.getenv("RENDER") else "local",
        "llm_engine": {
            "preprocess": Config.LLM_PREPROCESS_MODEL,
            "translate": Config.LLM_TRANSLATE_MODEL
        }
    }

@app.post("/upload")
async def upload_pdf(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...),
    font_family: str = "Noto Sans CJK JP",
    translation_scope: str = "all",
    is_mock: bool = False
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    processor = PDFProcessor()
    job_id = str(uuid.uuid4())
    input_path = os.path.join(UPLOAD_DIR, f"{job_id}.pdf")
    
    with open(input_path, "wb") as f:
        f.write(await file.read())
        
    document = await processor.initialize_document(input_path, file.filename)
    document.document_id = job_id
    document.app_settings.font_family_japanese = font_family
    document.translation_job.mode = translation_scope
    save_job(document)
    
    background_tasks.add_task(process_document_workflow, job_id, input_path, is_mock)
    
    return {"job_id": job_id}

@app.get("/status/{job_id}")
async def get_status(job_id: str):
    doc = load_job(job_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Job not found")
    return doc

@app.get("/download/{job_id}")
async def download_pdf(job_id: str):
    output_path = os.path.join(OUTPUT_DIR, f"{job_id}_translated.pdf")
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    doc = load_job(job_id)
    filename = f"JP_{doc.file_name}" if doc else "translated.pdf"
    
    return FileResponse(
        output_path, 
        media_type='application/pdf', 
        filename=filename
    )

async def process_document_workflow(job_id: str, input_path: str, is_mock: bool = False):
    doc = load_job(job_id)
    processor = PDFProcessor()
    mode_str = "mock" if is_mock else "real"
    
    try:
        doc.status = Status.PARSING
        save_job(doc)
        
        pages = []
        for i in range(1, doc.total_pages + 1):
            page = await processor.extract_page_data(input_path, i)
            pages.append(page)
            doc.progress = (i / doc.total_pages) * 15
            save_job(doc)
            
        doc.status = Status.CHUNKING
        doc.chunks = processor.calculate_chunks(doc, pages)
        save_job(doc)
        
        doc.status = Status.TRANSLATING
        total_chunks = len(doc.chunks)
        max_retries = 3
        
        for i, chunk in enumerate(doc.chunks):
            retry_count = 0
            while retry_count < max_retries:
                await processor.translate_chunk(chunk, mode=mode_str, scope=doc.translation_job.mode)
                if chunk.status == ChunkStatus.COMPLETED:
                    break
                retry_count += 1
                await asyncio.sleep(1)
            
            completed_count = sum(1 for c in doc.chunks if c.status == ChunkStatus.COMPLETED)
            doc.progress = 15 + (completed_count / total_chunks) * 70
            save_job(doc)
            
        doc.status = Status.RENDERING
        output_path = os.path.join(OUTPUT_DIR, f"{job_id}_translated.pdf")
        
        if any(c.status == ChunkStatus.COMPLETED for c in doc.chunks):
            await processor.build_final_pdf(input_path, output_path, doc)
            doc.status = Status.COMPLETED
        else:
            doc.status = Status.ERROR
            
        doc.progress = 100.0
        save_job(doc)
        
    except Exception as e:
        print(f"[LOG][DOC:{job_id}] Workflow Error: {e}")
        doc.status = Status.ERROR
        save_job(doc)

if __name__ == "__main__":
    import uvicorn
    # Renderは PORT 環境変数を使用して起動する必要がある
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
