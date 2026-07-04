"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         🏭 FACTORYEYE - INDUSTRIAL SAFETY                   ║
║                     Dark Mode SCADA Control Room Interface                  ║
║              Backend-Integrated: Database + Groq AI + Telegram             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date, timedelta
import time
import io
import numpy as np
import os

# Automatically add the winget FFmpeg installation to the system PATH for this process
# so that pydub/audiorecorder can find it without requiring a terminal restart.
ffmpeg_path = r"C:\Users\prade\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin"
if os.path.exists(ffmpeg_path) and ffmpeg_path not in os.environ.get("PATH", ""):
    os.environ["PATH"] += os.pathsep + ffmpeg_path

from ai_functions import generate_shift_report, transcribe_audio
from camera import run_camera_monitor
from alerts import send_telegram_alert
from database import (
    ACTIVE_BACKEND,
    HAZARD_TYPES,
    add_observation,
    get_all_observations,
    get_stats_for_dashboard,
    update_observation_status,
)

# ─────────────────────────────────────────────────────────────────────────────
# 1. GLOBAL CONFIG + CSS
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FactoryEye | Industrial Safety Command",
    page_icon="🏭",
    layout="wide",
)

CUSTOM_CSS = """
<style>
    #MainMenu {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    .stDeployButton {display: none !important;}
    [data-testid="stToolbar"] {visibility: hidden !important;}

    .stApp {
        background-color: #0e1117;
        background-image: radial-gradient(circle at 50% 0%, #1a1f2e 0%, #0e1117 100%);
    }
    .main .block-container {
        padding-top: 1rem; padding-bottom: 2rem; max-width: 1400px;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0px;
        background-color: #151b24;
        border-radius: 4px;
        padding: 4px;
        border: 1px solid #2a3544;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #a0a0a0 !important;
        font-family: 'Segoe UI', sans-serif;
        font-weight: 700;
        letter-spacing: 0.05em;
        padding: 0.7rem 1.2rem;
        border-radius: 3px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #f5a623 !important;
        color: #0a0a0a !important;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #f5a623 !important;
    }

    h1, h2, h3 {
        font-family: 'Segoe UI', 'Roboto', sans-serif !important;
        letter-spacing: 0.05em !important;
        text-transform: uppercase !important;
        font-weight: 700 !important;
    }
    h1 {
        color: #ffffff !important; font-size: 1.8rem !important;
        border-bottom: 2px solid #f5a623; padding-bottom: 0.5rem; margin-bottom: 1.5rem !important;
    }
    h2 { color: #e0e0e0 !important; font-size: 1.3rem !important; margin-top: 1.5rem !important; }
    h3 { color: #a0a0a0 !important; font-size: 1.1rem !important; }
    p, label, .stMarkdown { color: #c0c0c0 !important; font-family: 'Segoe UI', sans-serif !important; }
    [data-testid="stMetric"] {
        background-color: #1e2530 !important; border: 1px solid #2a3544 !important;
        border-radius: 4px !important; padding: 1.2rem !important;
        box-shadow: 0 4px 15px rgba(0,0,0,0.4) !important; transition: all 0.3s ease;
    }
    [data-testid="stMetric"]:hover {
        transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.5) !important;
    }
    [data-testid="stMetric"] > div:first-child {
        color: #a0a0a0 !important; font-size: 0.75rem !important;
        letter-spacing: 0.1em !important; text-transform: uppercase !important; font-weight: 600 !important;
    }
    [data-testid="stMetric"] > div:nth-child(2) {
        color: #ffffff !important; font-size: 2.2rem !important;
        font-weight: 700 !important; font-family: 'Courier New', monospace !important;
    }
    .stButton > button {
        background-color: #1e2530 !important; color: #f5a623 !important;
        border: 2px solid #f5a623 !important; border-radius: 2px !important;
        font-weight: 700 !important; letter-spacing: 0.08em !important;
        text-transform: uppercase !important; padding: 0.75rem 1.5rem !important;
        width: 100% !important; transition: all 0.2s ease !important;
        box-shadow: 0 4px 10px rgba(245, 166, 35, 0.15) !important;
    }
    .stButton > button:hover {
        background-color: #f5a623 !important; color: #0a0a0a !important;
        box-shadow: 0 6px 20px rgba(245, 166, 35, 0.3) !important; transform: translateY(-1px);
    }
    .stTextInput > div > div > input,
    .stSelectbox > div > div > div,
    .stTextArea > div > div > textarea {
        background-color: #151b24 !important; color: #ffffff !important;
        border: 1px solid #2a3544 !important; border-radius: 3px !important;
        font-family: 'Courier New', monospace !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #f5a623 !important; box-shadow: 0 0 8px rgba(245, 166, 35, 0.3) !important;
    }
    .terminal-output {
        background-color: #0a0a0a !important; border: 1px solid #00ff9d !important;
        border-radius: 3px !important; padding: 1.5rem !important;
        font-family: 'Courier New', monospace !important; color: #00ff9d !important;
        box-shadow: 0 0 20px rgba(0, 255, 157, 0.1) !important;
        white-space: pre-wrap !important; line-height: 1.6 !important;
    }
    .section-header {
        color: #f5a623; font-size: 0.85rem; font-weight: 700;
        letter-spacing: 0.15em; text-transform: uppercase;
        border-bottom: 1px solid #2a3544; padding-bottom: 0.5rem; margin: 1.5rem 0 1rem 0;
    }
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: #0a0a0a; }
    ::-webkit-scrollbar-thumb { background: #2a3544; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #f5a623; }
    @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
    @keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: 0.5; } }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# 2. LOGIN SYSTEM
# ─────────────────────────────────────────────────────────────────────────────
if "role" not in st.session_state:
    st.session_state.role = None
if "show_manager_login" not in st.session_state:
    st.session_state.show_manager_login = False

if st.session_state.role is None:
    st.markdown("<h1 style='text-align: center; margin-top: 5rem;'>🔐 FACTORYEYE SECURE LOGIN</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #a0a0a0; margin-bottom: 3rem;'>Select your authorization level to access the command center.</p>", unsafe_allow_html=True)
    
    _, col1, col2, _ = st.columns([1, 2, 2, 1])
    
    with col1:
        # Use native Streamlit containers with borders instead of raw HTML divs
        with st.container(border=True):
            st.markdown("<h3 style='text-align: center; margin-bottom: 1rem;'>👷 EMPLOYEE</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; font-size: 0.9rem; color: #888;'>Access incident reporting and view live camera feeds.</p>", unsafe_allow_html=True)
            st.write("") # spacing
            if st.button("ENTER AS EMPLOYEE", use_container_width=True):
                st.session_state.role = "Employee"
                st.rerun()
            
    with col2:
        with st.container(border=True):
            st.markdown("<h3 style='text-align: center; margin-bottom: 1rem;'>👔 MANAGER</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; font-size: 0.9rem; color: #888;'>Full dashboard access, resolve incidents, and view AI reports.</p>", unsafe_allow_html=True)
            st.write("") # spacing
            
            if not st.session_state.show_manager_login:
                if st.button("ENTER AS MANAGER", use_container_width=True):
                    st.session_state.show_manager_login = True
                    st.rerun()
            else:
                mgr_pass = st.text_input("Authorization Key", type="password", placeholder="Enter 'admin123'")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Login", use_container_width=True):
                        if mgr_pass == "admin123":
                            st.session_state.role = "Manager"
                            st.session_state.show_manager_login = False
                            st.rerun()
                        else:
                            st.error("Invalid Key")
                with c2:
                    if st.button("Cancel", use_container_width=True):
                        st.session_state.show_manager_login = False
                        st.rerun()
                
    st.stop()


# ─────────────────────────────────────────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────────────────────────────────────────
def _today_rows(rows):
    today = date.today()
    return [r for r in rows if isinstance(r.get("timestamp"), datetime) and r["timestamp"].date() == today]



# ═══════════════════════════════════════════════════════════════════════════════
# HEADER BAR
# ═══════════════════════════════════════════════════════════════════════════════
header_html = f"""
    <div style="display:flex;align-items:center;justify-content:space-between;padding:0.6rem 1rem;
        background:#151b24;border:1px solid #2a3544;border-radius:4px;margin-bottom:0.5rem;">
        <div style="display:flex;align-items:center;gap:10px;">
            <span style="font-size:1.4rem;">🏭</span>
            <span style="color:#f5a623;font-family:'Segoe UI',sans-serif;font-size:1.1rem;font-weight:700;letter-spacing:0.1em;">
                FACTORYEYE COMMAND CENTER
            </span>
            <span style="color:#00ff9d;font-family:'Courier New',monospace;font-size:0.75rem;margin-left:10px;padding:2px 6px;border:1px solid #00ff9d;border-radius:3px;">
                ROLE: {st.session_state.role.upper()}
            </span>
        </div>
        <div style="display:flex;align-items:center;gap:10px;">
            <div style="width:8px;height:8px;background:#00ff9d;border-radius:50%;box-shadow:0 0 8px #00ff9d;animation:pulse 2s infinite;"></div>
            <span style="color:#00ff9d;font-family:'Courier New',monospace;font-size:0.75rem;letter-spacing:0.1em;">
                ONLINE | {ACTIVE_BACKEND.upper()} | {datetime.now().strftime('%H:%M:%S')}
            </span>
        </div>
    </div>
"""
head_col1, head_col2 = st.columns([9, 1])
with head_col1:
    st.markdown(header_html, unsafe_allow_html=True)
with head_col2:
    if st.button("🚪 LOGOUT", use_container_width=True):
        st.session_state.role = None
        st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# TABS — Always visible, cannot be hidden by CSS
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.role == "Manager":
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 OVERVIEW",
        "📝 LOG HAZARD",
        "🎥 LIVE CAMERA",
        "🤖 AI REPORT"
    ])
else:
    # Employee Role
    tab2, tab3 = st.tabs([
        "📝 LOG HAZARD",
        "🎥 LIVE CAMERA"
    ])



# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1: 📊 OVERVIEW DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.role == "Manager":
    with tab1:
        st.markdown("<h1>📊 OVERVIEW DASHBOARD</h1>", unsafe_allow_html=True)

        try:
            stats = get_stats_for_dashboard()
        except Exception:
            stats = {"total": 0, "open": 0, "critical": 0, "by_hazard": {}, "by_status": {}, "worst_severity_by_hazard": {}}

        total = int(stats.get("total", 0))
        open_cnt = int(stats.get("open", 0))
        critical = int(stats.get("critical", 0))
        resolved = total - open_cnt

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("TOTAL INCIDENTS", f"{total:02d}")
        with m2:
            st.metric("CRITICAL ISSUES", f"{critical:02d}")
        with m3:
            st.metric("RESOLVED", f"{resolved:02d}")
        with m4:
            st.metric("OPEN / PENDING", f"{open_cnt:02d}")

        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown("<h2>📈 PARETO ANALYSIS</h2>", unsafe_allow_html=True)
            hazard_data = stats.get("by_hazard") or {}
            if hazard_data:
                hdf = pd.DataFrame([{"Hazard": k, "Count": v} for k, v in hazard_data.items()])
                hdf = hdf.sort_values("Count", ascending=False)
                hdf["Cumulative %"] = (hdf["Count"].cumsum() / hdf["Count"].sum() * 100).round(1)
                fig_pareto = go.Figure()
                fig_pareto.add_trace(go.Bar(x=hdf["Hazard"], y=hdf["Count"], marker_color="#f5a623",
                    name="Count", text=hdf["Count"], textposition="outside"))
                fig_pareto.add_trace(go.Scatter(x=hdf["Hazard"], y=hdf["Cumulative %"],
                    mode="lines+markers+text", name="Cum %", yaxis="y2",
                    line=dict(color="#00ff9d", width=3), marker=dict(size=10),
                    text=hdf["Cumulative %"].apply(lambda v: f"{v}%"), textposition="top center",
                    textfont=dict(color="#00ff9d", size=11)))
                fig_pareto.update_layout(
                    yaxis=dict(title=dict(text="Count", font=dict(color="#f5a623")), tickfont=dict(color="#c0c0c0"), gridcolor="#1e2530"),
                    yaxis2=dict(title=dict(text="Cumulative %", font=dict(color="#00ff9d")), tickfont=dict(color="#00ff9d"),
                        overlaying="y", side="right", range=[0, 110]),
                    xaxis=dict(tickfont=dict(color="#c0c0c0"), tickangle=-30),
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Courier New, monospace", color="#ffffff"),
                    showlegend=False, margin=dict(l=40, r=40, t=30, b=60), height=400)
                st.plotly_chart(fig_pareto, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Log your first observation to populate this chart.")

        with col_right:
            st.markdown("<h2>📊 STATUS BREAKDOWN</h2>", unsafe_allow_html=True)
            status_data = stats.get("by_status") or {}
            if status_data:
                sdf = pd.DataFrame([{"Status": k, "Count": v} for k, v in status_data.items()])
                fig_pie = px.pie(sdf, values="Count", names="Status", color="Status",
                    color_discrete_map={"Open": "#f5a623", "Closed": "#00ff9d"}, template="plotly_dark")
                fig_pie.update_traces(textinfo="label+percent", textfont=dict(size=12, color="#ffffff"),
                    marker=dict(line=dict(color="#0e1117", width=2)))
                fig_pie.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Courier New, monospace", color="#ffffff"), showlegend=False,
                    margin=dict(l=20, r=20, t=30, b=20), height=400)
                st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Status chart appears once observations exist.")

        st.markdown("<h2>🗂️ RECENT INCIDENT LOG</h2>", unsafe_allow_html=True)
        try:
            all_obs = get_all_observations()
        except Exception:
            all_obs = []
        recent = sorted(all_obs, key=lambda r: r.get("timestamp", datetime.min), reverse=True)[:12]
        if recent:
            display_df = pd.DataFrame([{
                "ID": r.get("id", ""),
                "TIME": r["timestamp"].strftime("%Y-%m-%d %H:%M") if isinstance(r.get("timestamp"), datetime) else "",
                "TYPE": r.get("hazard_type", ""), "DEPT": r.get("department", ""),
                "SEVERITY": r.get("severity", ""), "STATUS": r.get("status", ""), "SOURCE": r.get("source", "")
            } for r in recent])
            st.dataframe(display_df, use_container_width=True, hide_index=True, height=280)
            
            # UI to Resolve Incidents
            open_issues = [r for r in all_obs if r.get("status") == "Open"]
            if open_issues:
                with st.expander("✅ MARK INCIDENT AS RESOLVED"):
                    issue_opts = {r.get("id"): f"#{r.get('id')} - {r.get('hazard_type')} ({r.get('department')})" for r in open_issues}
                    selected_issue_id = st.selectbox("Select Open Incident", options=list(issue_opts.keys()), format_func=lambda x: issue_opts[x])
                    if st.button("Mark as Closed"):
                        if update_observation_status(selected_issue_id, "Closed"):
                            st.success(f"Incident #{selected_issue_id} resolved!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Failed to update status.")
        else:
            st.write("_No observations yet. Go to LOG HAZARD tab to create one._")



# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2: 📝 LOG NEW HAZARD
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("<h1>⚠️ FIELD INCIDENT REPORT</h1>", unsafe_allow_html=True)
    st.markdown("""
        <div style="background:#1e2530;border-left:4px solid #f5a623;padding:1rem;margin-bottom:1.5rem;border-radius:0 4px 4px 0;">
            <span style="color:#f5a623;font-family:'Courier New',monospace;font-size:0.85rem;font-weight:700;">
                📡 CONNECTED TO CENTRAL DATABASE | SECURE TRANSMISSION ENABLED
            </span>
        </div>
    """, unsafe_allow_html=True)

    # ─── Voice Capture (requires FFmpeg) ───
    st.markdown('<div class="section-header">🎙️ AI VOICE ASSISTANT (GROQ WHISPER)</div>', unsafe_allow_html=True)
    if "voice_signature" not in st.session_state:
        st.session_state.voice_signature = None
    if "observation_description" not in st.session_state:
        st.session_state.observation_description = ""

    st.markdown("""
        <div style="background:#151b24;border:1px solid #2a3544;padding:1rem;margin-bottom:1rem;border-radius:4px;">
            <span style="color:#00ff9d;font-family:'Courier New',monospace;font-size:0.8rem;font-weight:700;">
                🔒 SECURE BROWSER AUDIO API CONNECTED | ENCRYPTED TRANSMISSION
            </span>
        </div>
    """, unsafe_allow_html=True)

    audio_value = st.audio_input("Record or upload safety observations directly from your microphone:", key="voice_rec_main")

    if audio_value is not None:
        blob = audio_value.getvalue()
        signature = (len(blob), blob[:200])
        if st.session_state.voice_signature != signature:
            st.session_state.voice_signature = signature
            try:
                with st.spinner("🔍 AI is processing and transcribing audio..."):
                    transcript = transcribe_audio(blob)
            except Exception as e:
                st.error(f"AI Transcription failed: {e}")
                transcript = ""
            if transcript:
                prior = (st.session_state.observation_description or "").strip()
                st.session_state.observation_description = f"{prior}\n{transcript}".strip() if prior else transcript
                st.toast("Voice text merged into description field below.", icon="✅")
                st.rerun()
            else:
                st.warning("Transcription returned empty output. Make sure you speak clearly.")

    # ─── Form ───
    with st.form("incident_report_form", clear_on_submit=True):
        st.markdown('<div class="section-header">📋 INCIDENT DETAILS</div>', unsafe_allow_html=True)

        fc1, fc2 = st.columns(2)
        with fc1:
            reporter = st.text_input("REPORTER NAME", placeholder="Officer ID / Name")
            hazard_type = st.selectbox("HAZARD CLASSIFICATION", HAZARD_TYPES)
            severity = st.selectbox("THREAT LEVEL", ["Low", "Medium", "High", "Critical"])
        with fc2:
            department = st.selectbox("SECTOR / DEPARTMENT",
                ["Assembly Line", "Welding Bay", "Chemical Store", "Packaging", "Warehouse", "Loading Dock", "Office"])
            status = st.selectbox("INITIAL STATUS", ["Open", "Closed"])
            source = st.selectbox("REPORT SOURCE", ["Manual", "Voice", "Camera"])

        description = st.text_area("DETAILED OBSERVATION",
            value=st.session_state.get("observation_description", ""),
            height=120, placeholder="Describe the hazard in detail...")

        submitted = st.form_submit_button("🚨 SUBMIT TO CENTRAL DATABASE", use_container_width=True)

        if submitted:
            if not description.strip():
                st.error("Description cannot be empty.")
            else:
                payload = {
                    "reporter": reporter or "Anonymous",
                    "department": department,
                    "hazard_type": hazard_type,
                    "description": description.strip(),
                    "severity": severity,
                    "status": status,
                    "source": source,
                }
                try:
                    new_id = add_observation(payload)
                except Exception:
                    new_id = None

                if new_id:
                    st.success(f"✅ Observation #{new_id} logged successfully.")
                    st.session_state.observation_description = ""
                    st.session_state.voice_signature = None

                    if severity in ("High", "Critical"):
                        msg = (
                            f"🚨 *FACTORY EYE ALERT*\n\n"
                            f"⚠️ Severity: *{severity}*\n"
                            f"🔧 Type: {hazard_type}\n"
                            f"🏭 Dept: {department}\n"
                            f"📝 Issue: {payload['description']}\n"
                            f"👤 Reporter: {payload['reporter']}\n"
                            f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                        )
                        if send_telegram_alert(msg):
                            st.success("📲 Telegram alert sent to Safety Officer!")
                        else:
                            st.warning("Telegram alert could not be sent.")
                else:
                    st.error("Unable to save — database error.")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3: 🎥 LIVE CAMERA
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("<h1>🛑 LIVE PPE COMPLIANCE SCAN</h1>", unsafe_allow_html=True)
    st.markdown("""
        <div style="background:#1e2530;border-left:4px solid #ff4d4f;padding:1rem;margin-bottom:1rem;border-radius:0 4px 4px 0;">
            <span style="color:#ff4d4f;font-family:'Courier New',monospace;font-size:0.85rem;font-weight:700;">
                🎥 FEED 01 | Two-Stage YOLOv8 PPE Detection (person.pt + ppe.pt)
            </span>
        </div>
    """, unsafe_allow_html=True)
    run_camera_monitor()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4: 🤖 AI SHIFT REPORT
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.role == "Manager":
    with tab4:
        st.markdown("<h1>📋 END-OF-SHIFT AI ANALYSIS</h1>", unsafe_allow_html=True)
        st.markdown("""
            <div style="background:#1e2530;border-left:4px solid #00ff9d;padding:1rem;margin-bottom:1.5rem;border-radius:0 4px 4px 0;">
                <span style="color:#00ff9d;font-family:'Courier New',monospace;font-size:0.85rem;font-weight:700;">
                    🤖 AI ENGINE: GROQ LLAMA3-70B | WHISPER LARGE V3
                </span>
            </div>
        """, unsafe_allow_html=True)

        try:
            everything = get_all_observations()
        except Exception:
            everything = []

        todays = _today_rows(everything)

        info1, info2 = st.columns(2)
        with info1:
            st.metric("TODAY'S OBSERVATIONS", f"{len(todays):02d}")
        with info2:
            st.metric("TOTAL ALL-TIME", f"{len(everything):02d}")

        if not todays:
            st.markdown("""
                <div style="text-align:center;padding:3rem;background:#151b24;border:2px dashed #2a3544;border-radius:4px;margin-top:1rem;">
                    <div style="font-size:3rem;margin-bottom:1rem;">🤖</div>
                    <div style="color:#a0a0a0;font-family:'Courier New',monospace;font-size:0.9rem;letter-spacing:0.1em;">
                        NO OBSERVATIONS FOR TODAY<br>Log incidents first, then generate the report.
                    </div>
                </div>
            """, unsafe_allow_html=True)
        else:
            if "ai_report_body" not in st.session_state:
                st.session_state.ai_report_body = ""

            if st.button("🤖 GENERATE AI REPORT", use_container_width=True):
                descriptions = [str(row.get("description", "")) for row in todays]
                try:
                    with st.spinner("🔍 AI is analyzing shift data... Running pattern recognition..."):
                        st.session_state.ai_report_body = generate_shift_report(descriptions)
                except Exception:
                    st.session_state.ai_report_body = "Report generation failed. Please retry."

            if st.session_state.get("ai_report_body"):
                st.markdown(f'<div class="terminal-output">{st.session_state.ai_report_body}</div>', unsafe_allow_html=True)
                st.download_button(
                    label="📥 DOWNLOAD REPORT (.txt)",
                    data=st.session_state.ai_report_body,
                    file_name=f"FactoryEye_ShiftReport_{datetime.now().strftime('%Y%m%d')}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
