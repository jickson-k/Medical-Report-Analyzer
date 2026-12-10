from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

import shutil
import os
import re
import uuid
import pdfplumber
from PIL import Image
import pytesseract

# Tesseract OCR Path
pytesseract.pytesseract.tesseract_cmd = \
r"C:\Program Files\Tesseract-OCR\tesseract.exe"

app = FastAPI()

templates = Jinja2Templates(directory="templates")

os.makedirs("uploads", exist_ok=True)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


@app.post("/predict", response_class=HTMLResponse)
async def predict(
    request: Request,
    file: UploadFile = File(...)
):

    allowed_extensions = (
        ".pdf",
        ".jpg",
        ".jpeg",
        ".png"
    )

    if not file.filename.lower().endswith(allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail="Upload PDF, JPG, JPEG or PNG file."
        )

    extension = os.path.splitext(file.filename)[1]

    filepath = os.path.join(
        "uploads",
        f"{uuid.uuid4().hex}{extension}"
    )

    try:

        # Save Uploaded File
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        text = ""

        # Read PDF
        if extension.lower() == ".pdf":

            with pdfplumber.open(filepath) as pdf:

                for page in pdf.pages:

                    page_text = page.extract_text()

                    if page_text:
                        text += page_text + "\n"

        # OCR for Images
        else:

            image = Image.open(filepath)

            text = pytesseract.image_to_string(image)

        if not text.strip():
            text = "No readable text found."

        text_lower = text.lower()

        # Report Type Detection
        report_type = "Unknown"

        if "hemoglobin" in text_lower:
            report_type = "Blood Test Report"

        elif "ecg" in text_lower:
            report_type = "ECG Report"

        elif "prescription" in text_lower:
            report_type = "Prescription"

        elif "x-ray" in text_lower:
            report_type = "X-Ray Report"

        elif "mri" in text_lower:
            report_type = "MRI Report"

        # Name
        name = "Not Found"

        match = re.search(
            r"Name\s*[:\-]\s*([A-Za-z ]+)",
            text,
            re.IGNORECASE
        )

        if match:
            name = match.group(1).strip()

        # Age
        age = "Not Found"

        match = re.search(
            r"Age\s*[:\-]\s*(\d+)",
            text,
            re.IGNORECASE
        )

        if match:
            age = match.group(1)

        # Hemoglobin
        hemoglobin = "Not Found"

        match = re.search(
            r"Hemoglobin\s*[:\-]?\s*([\d.]+)",
            text,
            re.IGNORECASE
        )

        if match:
            hemoglobin = match.group(1)

        # Glucose
        glucose = "Not Found"

        match = re.search(
            r"Glucose\s*[:\-]?\s*([\d.]+)",
            text,
            re.IGNORECASE
        )

        if match:
            glucose = match.group(1)

        # Cholesterol
        cholesterol = "Not Found"

        match = re.search(
            r"Cholesterol\s*[:\-]?\s*([\d.]+)",
            text,
            re.IGNORECASE
        )

        if match:
            cholesterol = match.group(1)

        # Diabetes Risk
        diabetes_risk = "Unknown"

        try:
            if glucose != "Not Found":

                if float(glucose) > 140:
                    diabetes_risk = "High Risk"
                else:
                    diabetes_risk = "Normal"

        except:
            pass

        # Cholesterol Risk
        cholesterol_risk = "Unknown"

        try:
            if cholesterol != "Not Found":

                if float(cholesterol) > 200:
                    cholesterol_risk = "High Risk"
                else:
                    cholesterol_risk = "Normal"

        except:
            pass

        # Hemoglobin Risk
        hemoglobin_risk = "Unknown"

        try:
            if hemoglobin != "Not Found":

                if float(hemoglobin) < 12:
                    hemoglobin_risk = "Low Hemoglobin"
                else:
                    hemoglobin_risk = "Normal"

        except:
            pass

        # Disease Detection
        diseases = []

        try:
            if glucose != "Not Found" and float(glucose) > 140:
                diseases.append("Diabetes Risk")
        except:
            pass

        try:
            if cholesterol != "Not Found" and float(cholesterol) > 200:
                diseases.append("Heart Disease Risk")
        except:
            pass

        try:
            if hemoglobin != "Not Found" and float(hemoglobin) < 12:
                diseases.append("Possible Anemia")
        except:
            pass

        if not diseases:
            diseases.append("No Major Risks Found")

        # Summary
        summary = []

        if diabetes_risk == "High Risk":
            summary.append("High Blood Sugar Detected")

        if cholesterol_risk == "High Risk":
            summary.append("High Cholesterol Detected")

        if hemoglobin_risk == "Low Hemoglobin":
            summary.append("Possible Anemia")

        if not summary:
            summary.append("No major abnormalities detected")

        return templates.TemplateResponse(
            request=request,
            name="result.html",
            context={
                "filename": file.filename,
                "name": name,
                "age": age,
                "report_type": report_type,
                "hemoglobin": hemoglobin,
                "glucose": glucose,
                "cholesterol": cholesterol,
                "diabetes_risk": diabetes_risk,
                "cholesterol_risk": cholesterol_risk,
                "hemoglobin_risk": hemoglobin_risk,
                "summary": summary,
                "diseases": diseases,
                "text": text
            }
        )

    finally:

        await file.close()

        if os.path.exists(filepath):
            os.remove(filepath)


if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )