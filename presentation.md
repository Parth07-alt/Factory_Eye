# FactoryEye Presentation Summary

## 📌 Project Summary (Elevator Pitch)
**FactoryEye** is an AI-powered industrial safety and surveillance system designed to function as a modern SCADA (Supervisory Control and Data Acquisition) control room. It leverages **YOLOv8 computer vision** for real-time person and Personal Protective Equipment (PPE) detection to ensure workplace safety compliance. It goes beyond simple camera monitoring by integrating **Groq Whisper AI** for voice-assisted hazard reporting, an SQLite database for incident tracking, automated **Telegram alerts** for critical threats, and **Groq Llama-3** to auto-generate end-of-shift safety reports. 

---

## 🎓 How to Present to Your Teacher

A strong presentation should tell a story: **Problem -> Solution -> Live Demo -> Tech Stack.**

### 1. The Hook (The Problem)
**What to say:** "Good morning/afternoon. In modern factories, safety is critical, but monitoring compliance (like wearing helmets or vests) is mostly manual and prone to human error. When incidents happen, reporting is slow and paper-based."

### 2. The Solution (Introduce FactoryEye)
**What to say:** "To solve this, I developed **FactoryEye**. It is a smart, automated command center that monitors safety in real-time, logs hazards instantly using AI voice recognition, and alerts supervisors immediately via their phones."

### 3. The Live Demo (Walk through the Tabs)
Open your Streamlit app (`http://localhost:8502`) and walk through the tabs one by one:
* **Tab 1: Overview Dashboard:** Show them the analytics. Point out how you track total incidents, critical issues, and show the pie charts/pareto analysis.
* **Tab 3: Live Camera:** Show the real-time YOLOv8 integration. Explain how it detects if a worker is present and whether they are complying with PPE rules. This is the "wow" factor of your project.
* **Tab 2: Log Hazard (The Voice Feature):** Demonstrate logging an incident. Emphasize that workers don't need to type; they can just speak into the system, and **Groq Whisper AI** transcribes it. Show how logging a "Critical" incident instantly fires off a **Telegram alert**.
* **Tab 4: AI Report:** Generate the shift report. Explain that instead of supervisors spending an hour writing daily reports, **Groq Llama-3 AI** reads all the day's logs and summarizes them instantly.

### 4. The Tech Stack (Show your technical skills)
* **Frontend/Dashboard:** Streamlit (Python) with custom CSS.
* **Computer Vision:** YOLOv8 (Two-stage detection).
* **AI & NLP:** Groq API (Whisper for voice-to-text, Llama3-70B for text summarization).
* **Backend/Alerts:** SQLite and Telegram Bot API.

### 5. Conclusion
**What to say:** "By combining computer vision, generative AI, and real-time alerts, FactoryEye proves that we can make industrial environments proactively safer. Thank you, I am open to any questions."
