import logging
from io import BytesIO
import fitz  # PyMuPDF
import docx
from fastapi import APIRouter, File, UploadFile, HTTPException

from services.text_service import detect_text
from utils.database import save_detection

router = APIRouter()
logger = logging.getLogger(__name__)

# Max text buffer to avoid blowing up transformer limits (e.g. max 5000 chars)
MAX_DOCUMENT_CHARS = 10000

@router.post("/document")
async def detect_document(file: UploadFile = File(...)):
    """
    Extracts text from PDF, DOCX, or TXT formats and runs it through the semantic AI detector.
    """
    content = await file.read()
    filename = (file.filename or "").lower()
    
    if not (filename.endswith(".pdf") or filename.endswith(".docx") or filename.endswith(".txt")):
        raise HTTPException(
            status_code=400, 
            detail="Invalid file format. Only PDF, DOCX, or TXT are supported."
        )

    # 1. Extract Text based on type
    extracted_text = ""
    try:
        if filename.endswith(".pdf"):
            doc = fitz.open(stream=content, filetype="pdf")
            for page in doc:
                extracted_text += page.get_text()
            doc.close()
        
        elif filename.endswith(".docx"):
            document = docx.Document(BytesIO(content))
            extracted_text = "\n".join([para.text for para in document.paragraphs])
            
        elif filename.endswith(".txt"):
            extracted_text = content.decode("utf-8", errors="ignore")
            
    except Exception as e:
        logger.error(f"Failed to parse document: {e}")
        raise HTTPException(status_code=400, detail="Failed to extract text from the document. It might be corrupted or image-based.")

    extracted_text = extracted_text.strip()
    
    if len(extracted_text) < 50:
        raise HTTPException(
            status_code=400, 
            detail="The document is virtually empty or only contains images. Not enough data to analyze."
        )
        
    # Cap string length so we don't blow out the RoBERTa tokenizer
    extracted_text = extracted_text[:MAX_DOCUMENT_CHARS]

    # 2. Run analysis using text engine
    try:
        result = detect_text(extracted_text)
        prediction = result["prediction"]
        confidence = result["confidence"]
        explain = result["explanation"]
    except Exception as e:
        logger.error("Text internal routing failed: %s", e)
        raise HTTPException(status_code=500, detail="Internal text processing failed.")

    # 3. Form result payload
    response_data = {
        "prediction": prediction,
        "confidence": confidence,
        "explanation": f"Document semantic analysis: {explain}"
    }

    # 4. Async save to Supabase
    try:
        await save_detection(
            file_type="document",
            prediction=prediction,
            confidence=confidence,
            explanation=response_data["explanation"]
        )
    except Exception as save_err:
        logger.warning(f"Could not persist document to Supabase: {save_err}")

    return response_data
