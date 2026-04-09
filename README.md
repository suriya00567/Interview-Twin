# InterviewTwin CPIS

InterviewTwin CPIS is a full-stack, AI-powered platform designed to provide a cohesive interview practice and resume analysis experience. The application acts as a digital "Interview Twin", allowing students to upload resumes, practice interview questions with audio, and receive immediate, actionable metrics. It also features a dedicated faculty dashboard for batch analytics and student tracking.

## Architecture & Technology Stack

The project operates as a distributed system comprised of three main components:

### 1. Frontend (User Interface)
- **Framework**: React 19 built with Vite.
- **Styling**: TailwindCSS with CSS custom properties for theming.
- **Animations & 3D**: `framer-motion` for smooth UI transitions, and `@react-three/fiber` / `@react-three/drei` for 3D interactive elements.
- **Routing**: `react-router-dom` for navigation between Student and Faculty views.
- **Charts**: `recharts` for visualizing analytics.
- **Execution**: Runs on port `5173`.

### 2. Main Backend (Core API)
- **Framework**: FastAPI (Python).
- **Database**: SQLite with SQLAlchemy ORM.
- **Authentication**: JWT (JSON Web Tokens) with `bcrypt` password hashing for secure login.
- **Role-based Access Control**: Strictly differentiates between `student` and `faculty` roles.
- **Functionality**: Manages user accounts, validates payloads, acts as a proxy to the AI microservice, and persists structured data (interview sessions, scores, transcripts) to the database securely.
- **Execution**: Runs on port `8002`.

### 3. AI Engine (Isolated ML Microservice)
- **Framework**: FastAPI (Python), running as an independent compute-heavy decoupling unit.
- **Machine Learning Capabilities**:
  - **Speech-to-Text**: Utilizes `faster-whisper` for highly accurate offline audio transcription.
  - **Resume Parsing**: Employs `pdfplumber` to iteratively extract semantic text from PDF files.
  - **Natural Language Parsing**: Uses `sentence-transformers` for deep semantic scoring.
- **Evaluation Mechanism**: 
  - **Resume Service**: Dynamic skill extraction mapped to specific domains (e.g., Software Engineering, Data Analyst). Uses hardcoded heuristic matching to calculate relevance, penalty traps, and score inflation based on core vs soft skills.
  - **Speech Analytics**: Transcribes real-time audio, tracking metrics such as WPM (Words Per Minute) and filler word frequencies. Computes aggregate readiness and confidence scores.
- **Execution**: Runs on port `8001`.

## Core Features

- **Resume Analysis Pipeline**: Students upload resumes alongside a target job role. The AI engine parses out the PDF content, actively maps domain-specific traits, filters out irrelevant inputs, and generates a dynamic match score (0-100) detailing how strongly the resume aligns with the core competency of the role.
- **Mock Interviews**: Students can record audio to answer generated interview questions dynamically based on difficulty and domain. The service extracts crucial delivery metrics and flags poor communication habits.
- **Risk Assessment Module**: The system actively flags sessions as "At Risk" if the applicant's filler word density exceeds 10 instances or if the overall readiness score plummets below a predefined threshold (40%).
- **Faculty Dashboard**: Equips faculty personnel with high-level batch analytics across the entire student pool, and enables them to deep-dive into individual candidate profiles and historical session trajectories.

## Getting Started

### Prerequisites
- **Node.js**: v18 or newer
- **Python**: 3.10+
- **FFmpeg**: Required in your system PATH for the `faster-whisper` audio processing library to function correctly.

### Installation & Execution

The project relies on a centralized Windows batch script to orchestrate the launch of all isolated microservices in parallel, utilizing separate command windows.

1. **Navigate to the Project Root:**
   Ensure you are in the top-level directory containing the `start_all.bat` file.

2. **Initialize the Ecosystem:**
   Run the batch script to automatically activate virtual environments, install any runtime variances, and boot the AI Engine, Backend API, and Frontend concurrently:
   ```cmd
   start_all.bat
   ```

3. **Service Endpoints:**
   - **Frontend App**: [http://localhost:5173](http://localhost:5173)
   - **Main Backend API**: [http://localhost:8002](http://localhost:8002) (API Documentation: [http://localhost:8002/docs](http://localhost:8002/docs))
   - **AI Engine API**: [http://localhost:8001](http://localhost:8001) (API Documentation: [http://localhost:8001/docs](http://localhost:8001/docs))

## File Overview
- `start_all.bat`: Automates system startup.
- `ai_engine/`: Contains the ML pipelines, resume/speech service modules.
- `backend/`: Core SQL integration and JWT authentication gateway.
- `frontend/`: The full React interface logic and component tree.
