# FactoryEye: Industrial AI Safety System
## Product Requirements Document (PRD)

### 1. Product Overview
**Product Name:** FactoryEye
**Description:** A next-generation AI-powered industrial safety dashboard designed to automate hazard reporting, monitor PPE compliance in real-time, and generate intelligent shift-end summaries.
**Target Audience:** Safety Officers, Shift Managers, and Industrial Plant Floor Operators.
**Tech Stack:** Python, Streamlit, Ultralytics YOLOv8, OpenCV, SQLite, Groq (Whisper V3 & Llama 3.3), and Telegram Bot API.

---

### 2. Core Features & Functionality

#### A. Centralized Overview Dashboard
* **Real-time Metrics:** Displays Total Incidents, Critical Issues, Resolved, and Open/Pending observations.
* **Pareto Analysis:** A Pareto chart (built with Plotly) to identify the most frequent hazard classifications.
* **Threat Distribution:** A donut chart displaying the breakdown of severity levels (Low, Medium, High, Critical).

#### B. Intelligent Hazard Logging
* **Manual & Voice Reporting:** Users can log hazards by typing details or using an integrated audio recorder.
* **Voice-to-Text AI:** Integrates Groq's Whisper Large V3 to accurately transcribe spoken safety observations into the database.
* **Automated Alerting:** If a hazard is marked as "High" or "Critical", the system instantly pushes a real-time notification to the designated Safety Officer via Telegram.

#### C. Live Camera PPE Monitor
* **Two-Stage YOLOv8 Pipeline:** 
  1. Detects people in the live camera feed using `person.pt`.
  2. Crops the detected person and runs `ppe.pt` to detect Hard-hats, Gloves, Masks, Glasses, Boots, Vests, etc.
* **Compliance Validation:** If a worker is missing mandatory PPE (e.g., Hard-hat), the system flags a "🔴 VIOLATION DETECTED" overlay in red.
* **One-Click Violation Logging:** Allows operators to instantly log the camera-detected violation into the central database and ping the Safety Officer.

#### D. End-of-Shift AI Report
* **Automated Summarization:** Aggregates all logged hazards for the current day.
* **Llama 3.3 Integration:** Sends the day's observations to Groq's `llama-3.3-70b-versatile` model.
* **Structured Output:** The AI produces a professional 3-point memo covering: (1) Dominant risks, (2) Urgent open exposures, (3) Concrete actions for the incoming shift.
* **Downloadable Report:** Users can download the AI summary as a `.txt` file for compliance tracking.

---

### 3. System Architecture & Dependencies

**Frontend:** Streamlit (`app.py`) - Manages the UI, tabs, interactive forms, and live video fragment rendering.
**Backend / Database:** SQLite (`database.py`) - A robust local database storing `observations` with schema: ID, timestamp, reporter, department, hazard_type, description, severity, status, source.
**Computer Vision:** `camera.py` - Connects to local OpenCV (`cv2.VideoCapture`), downscales to 640x480 for performance, and runs Ultralytics YOLOv8 inference.
**AI Cloud Processing:** `ai_functions.py` - Connects to Groq API for sub-second audio transcription and LLM inference.
**Alerting Engine:** `alerts.py` - Uses Python `requests` to securely ping the Telegram Bot API (`sendMessage`) using credentials stored in `.env`.

---

### 4. Setup & Deployment Requirements
1. **FFmpeg:** Required on the host OS for `pydub` and Streamlit audio recording processing.
2. **Environment Variables (`.env`):**
   * `TELEGRAM_BOT_TOKEN`
   * `TELEGRAM_CHAT_ID`
   * `GROQ_API_KEY`
3. **YOLO Weights:** `person.pt` and `ppe.pt` must be located in the `weights/` directory.

---

### 5. Future Enhancements (V2)
* Support for multiple IP camera feeds (RTSP streams).
* Historical trend analysis and automated monthly PDF generation.
* Integration with enterprise SSO and Active Directory.
