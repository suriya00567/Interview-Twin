import os
import shutil
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import List

import models, schemas, crud, auth
from database import engine, get_db
import requests
from dotenv import load_dotenv

load_dotenv()

AI_ENGINE_URL = os.getenv("AI_ENGINE_URL", "http://localhost:8001")

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="InterviewTwin CPIS API")

# Configure CORS for local React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], # Must be specific if credentials=True
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Directory for uploads
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Helper: Get current user
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        from jose import jwt, JWTError
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = schemas.TokenData(email=email)
    except JWTError:
        raise credentials_exception
    user = crud.get_user_by_email(db, email=token_data.email)
    if user is None:
        raise credentials_exception
    return user

def require_role(role: str):
    def role_checker(current_user: models.User = Depends(get_current_user)):
        if current_user.role != role:
            raise HTTPException(status_code=403, detail=f"Operation not permitted. Requires {role} role.")
        return current_user
    return role_checker

@app.post("/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db=db, user=user)

@app.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = crud.get_user_by_email(db, email=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email, "role": user.role}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "role": user.role}

# --- STUDENT ROUTES ---

@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(...),
    role: str = Form("Software Engineer"),
    current_user: models.User = Depends(require_role("student")),
    db: Session = Depends(get_db)
):
    filepath = os.path.join(UPLOAD_DIR, f"{current_user.id}_{file.filename}")
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Analyze Resume via isolated AI Engine microservice
    try:
        with open(filepath, 'rb') as f:
            res = requests.post(f"{AI_ENGINE_URL}/analyze-resume", files={"resume": f}, data={"role": role})
            res.raise_for_status()
            resume_extracted_data = res.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Engine Resume Error: {str(e)}")
    
    # Save to DB
    resume_data = schemas.ResumeDataCreate(
        extracted_text=resume_extracted_data["text"],
        skills=resume_extracted_data["skills"],
        skill_score=resume_extracted_data["score"]
    )
    crud.save_resume_data(db, current_user.id, resume_data)
    
    return {"message": "Resume uploaded successfully", "data": resume_extracted_data}

@app.post("/analyze-resume")
async def analyze_resume(
    resume: UploadFile = File(...),
    role: str = Form("Software Engineer"),
    current_user: models.User = Depends(require_role("student"))
):
    try:
        file_content = await resume.read()
        res = requests.post(f"{AI_ENGINE_URL}/analyze-resume", files={"resume": (resume.filename, file_content, resume.content_type)}, data={"role": role})
        res.raise_for_status()
        return res.json()
    except requests.exceptions.HTTPError as e:
        error_msg = res.text if res else str(e)
        raise HTTPException(status_code=res.status_code if res else 500, detail=f"AI Engine Resume Error: {error_msg}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Engine Resume Error: {str(e)}")

@app.post("/initialize-session")
async def initialize_session(
    domain: str = Form(...),
    current_user: models.User = Depends(require_role("student"))
):
    try:
        res = requests.post(f"{AI_ENGINE_URL}/initialize-session", data={"domain": domain})
        res.raise_for_status()
        return res.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Engine Session Error: {str(e)}")

@app.post("/analyze")
async def analyze_interview(
    file: UploadFile = File(...),
    expected_answer: str = Form(""),
    current_question: str = Form(""),
    difficulty: str = Form("easy"),
    current_user: models.User = Depends(require_role("student")),
    db: Session = Depends(get_db)
):
    filepath = os.path.join(UPLOAD_DIR, f"{current_user.id}_{file.filename}")
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Perform Analysis via powerful AI isolated microservice
    try:
        with open(filepath, 'rb') as f:
            payload = {
                "role": expected_answer if expected_answer else "Software Engineer",
                "current_question": current_question,
                "difficulty": difficulty
            }
            res = requests.post(f"{AI_ENGINE_URL}/analyze", files={"audio": f}, data=payload)
            res.raise_for_status()
            ai_data = res.json()
            
            # Map expansive AI Engine schema backwards to legacy simple frontend dashboard schema
            analysis_res = {
                "transcription": ai_data["transcript"],
                "score": int(ai_data["analysis"]["readiness_score"]),
                "confidence": int(ai_data["metrics"]["confidence_score"]),
                "filler_count": ai_data["metrics"]["filler_count"],
                "wpm": int(ai_data["metrics"]["wpm"]),
                "risk_flag": "Yes" if ai_data["metrics"]["filler_count"] > 10 or ai_data["analysis"]["readiness_score"] < 40 else "No",
                "adaptive": ai_data.get("adaptive", None) # Inject new state engine
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Engine Integration Logic Error: {str(e)}")
        
    # Create DB session
    session = crud.create_interview_session(db, current_user.id, filepath)
    session.transcription = analysis_res["transcription"]
    
    # Save results securely
    result_data = schemas.AnalysisResultBase(
        score=analysis_res["score"],
        confidence=analysis_res["confidence"],
        filler_count=analysis_res["filler_count"],
        wpm=analysis_res["wpm"],
        risk_flag=analysis_res["risk_flag"]
    )
    crud.save_analysis_result(db, session.id, result_data)
    
    return {"message": "Analysis completed", "result": analysis_res}

@app.get("/results")
def get_results(current_user: models.User = Depends(require_role("student")), db: Session = Depends(get_db)):
    sessions = crud.get_student_sessions(db, current_user.id)
    if not sessions:
        return {"results": []}
    
    latest_session = sessions[-1]
    return {
        "latest": latest_session.result,
        "history": [s.result for s in sessions if s.result is not None]
    }

@app.get("/history", response_model=List[schemas.InterviewSessionResponse])
def get_history(current_user: models.User = Depends(require_role("student")), db: Session = Depends(get_db)):
    return crud.get_student_sessions(db, current_user.id)

# --- FACULTY ROUTES ---

@app.get("/students")
def get_students(current_user: models.User = Depends(require_role("faculty")), db: Session = Depends(get_db)):
    students = db.query(models.User).filter(models.User.role == "student").all()
    return students

@app.get("/student/{student_id}")
def get_student_details(student_id: int, current_user: models.User = Depends(require_role("faculty")), db: Session = Depends(get_db)):
    student = crud.get_user(db, student_id)
    if not student or student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found")
    
    history = crud.get_student_sessions(db, student_id)
    return {"student": student, "history": history}

@app.get("/analytics")
def get_faculty_analytics(current_user: models.User = Depends(require_role("faculty")), db: Session = Depends(get_db)):
    return crud.get_batch_analytics(db)

@app.get("/")
def read_root():
    return {"message": "Welcome to InterviewTwin CPIS API"}
