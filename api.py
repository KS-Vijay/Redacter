from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
import uuid
from redact import redact_docx

app = FastAPI(
    title="PII Redaction API",
    description="An API to redact PII from .docx files without needing a frontend.",
    version="1.0.0"
)

# Allow CORS so if you ever want to add a frontend later, it works easily
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directory to temporarily store uploaded and redacted files
TEMP_DIR = "temp_files"
os.makedirs(TEMP_DIR, exist_ok=True)

@app.get("/")
def read_root():
    return {"message": "PII Redaction API is running! Send a POST request with a .docx file to /redact"}

@app.post("/redact")
async def redact_file(file: UploadFile = File(...)):
    if not file.filename.endswith('.docx'):
        return {"error": "Only .docx files are supported."}
        
    # Generate unique filenames to prevent collisions if multiple people use it at once
    unique_id = str(uuid.uuid4())
    input_path = os.path.join(TEMP_DIR, f"input_{unique_id}.docx")
    output_path = os.path.join(TEMP_DIR, f"redacted_{unique_id}.docx")
    
    # Save the uploaded file to disk temporarily
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        # Run the redaction logic
        redact_docx(input_path, output_path)
        
        # Return the file as a downloadable response
        return FileResponse(
            path=output_path, 
            filename=f"Redacted_{file.filename}",
            media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
    except Exception as e:
        return {"error": f"Failed to process the document: {str(e)}"}
    finally:
        # Clean up the original input file (we leave the output file for the FileResponse to send, 
        # a more robust setup would clean it up via a background task after sending)
        if os.path.exists(input_path):
            os.remove(input_path)

if __name__ == "__main__":
    import uvicorn
    # This runs the API locally on port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
