"""
Live camera monitor with Ultralytics YOLOv8 overlay.

Two-stage PPE detection pipeline (matching the cloned repo):
  1. person.pt  → detect people in the full frame
  2. ppe.pt     → detect PPE items on each cropped person region

PPE classes (from repo): Hard-hat, Gloves, Mask, Glasses, Boots, Vest, PPE-suit
"""

from __future__ import annotations

import datetime as dt
import os
from typing import Optional, Tuple

import cv2
import numpy as np
import streamlit as st

from database import add_observation

# ─────────────────────────────────────────────────────────────────────────────
# PPE Class Names (from inference.py in the cloned repo)
# ─────────────────────────────────────────────────────────────────────────────
PPE_CLASS_NAMES = {
    0: 'Hard-hat',
    1: 'Gloves',
    2: 'Mask',
    3: 'Glasses',
    4: 'Boots',
    5: 'Vest',
    6: 'PPE-suit',
}

# Items we specifically track for compliance
REQUIRED_PPE = {'Hard-hat'}  # Add 'Vest', 'Gloves' etc. as needed


def _resolve_weights():
    """Find person.pt and ppe.pt in the weights folder or project root."""
    base = os.path.dirname(os.path.abspath(__file__))
    weights_dir = os.path.join(base, "Yolov8_Person_and_PPE_detection", "weights")

    person_path = os.path.join(weights_dir, "person.pt")
    ppe_path = os.path.join(weights_dir, "ppe.pt")

    # Fallback: check project root
    if not os.path.isfile(person_path):
        person_path = os.path.join(base, "person.pt")
    if not os.path.isfile(ppe_path):
        ppe_path = os.path.join(base, "ppe.pt")

    return person_path, ppe_path


def _load_models_once():
    """Load both YOLO models once per Streamlit session."""
    if "ppe_models_loaded" in st.session_state:
        return (
            st.session_state.get("person_model"),
            st.session_state.get("ppe_model"),
            st.session_state.get("model_load_error"),
        )

    person_path, ppe_path = _resolve_weights()
    person_model = None
    ppe_model = None
    err = None

    try:
        from ultralytics import YOLO

        if os.path.isfile(person_path) and os.path.isfile(ppe_path):
            person_model = YOLO(person_path)
            ppe_model = YOLO(ppe_path)
        else:
            missing = []
            if not os.path.isfile(person_path):
                missing.append(f"person.pt ({person_path})")
            if not os.path.isfile(ppe_path):
                missing.append(f"ppe.pt ({ppe_path})")
            err = f"Missing weight files: {', '.join(missing)}"
    except Exception as exc:
        err = str(exc)

    st.session_state.person_model = person_model
    st.session_state.ppe_model = ppe_model
    st.session_state.model_load_error = err
    st.session_state.ppe_models_loaded = True
    return person_model, ppe_model, err


def _open_capture_once() -> Optional[cv2.VideoCapture]:
    """Reuse a single VideoCapture across reruns."""
    cap = st.session_state.get("factory_cam_cap")
    if cap is not None and cap.isOpened():
        return cap
    if cap is not None:
        try:
            cap.release()
        except Exception:
            pass
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.session_state.factory_cam_cap = None
        st.session_state.cam_streaming = False
        return None
    st.session_state.factory_cam_cap = cap
    return cap


def run_camera_monitor() -> None:
    """
    Streamlit entry: live preview, two-stage PPE detection, violation logging.

    Pipeline per frame:
      1. person.pt detects people → green bounding boxes
      2. For each person crop, ppe.pt detects PPE items → blue boxes
      3. If a person has NO Hard-hat detected → RED "VIOLATION" overlay
    """
    if "violation_on_screen" not in st.session_state:
        st.session_state.violation_on_screen = False
    if "cam_streaming" not in st.session_state:
        st.session_state.cam_streaming = False

    person_model, ppe_model, load_err = _load_models_once()

    if load_err:
        st.warning(f"⚠️ YOLO weights issue: {load_err}")
        st.info("Place `person.pt` and `ppe.pt` in `Yolov8_Person_and_PPE_detection/weights/`")
    else:
        st.success("✅ AI Models Loaded: `person.pt` + `ppe.pt` (Two-Stage PPE Pipeline)")

    frame_slot = st.empty()

    # Controls
    ctrl = st.columns([1, 1, 3])
    with ctrl[0]:
        if st.button("▶ START CAMERA", key="cam_btn_start"):
            st.session_state.cam_streaming = True
    with ctrl[1]:
        if st.button("⏹ STOP CAMERA", key="cam_btn_stop"):
            st.session_state.cam_streaming = False
            cap = st.session_state.get("factory_cam_cap")
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
            st.session_state.factory_cam_cap = None
    with ctrl[2]:
        st.markdown(f"""
            <div style="padding:0.5rem;background:#151b24;border:1px solid #2a3544;border-radius:3px;">
                <span style="color:{'#ff4d4f' if st.session_state.violation_on_screen else '#00ff9d'};font-family:'Courier New',monospace;font-size:0.8rem;font-weight:700;">
                    {'🔴 VIOLATION DETECTED' if st.session_state.violation_on_screen else '🟢 ALL CLEAR — NO VIOLATIONS'}
                </span>
            </div>
        """, unsafe_allow_html=True)

    # Log violation button
    log_area = st.columns([1, 2])
    with log_area[0]:
        log_pressed = st.button("🚨 LOG CAMERA VIOLATION", type="primary", key="cam_log_violation")
    with log_area[1]:
        st.caption("Saves the current violation to the database and sends a Telegram alert.")

    if log_pressed:
        try:
            if st.session_state.violation_on_screen:
                payload = {
                    "reporter": "Vision System",
                    "department": "Plant Floor",
                    "hazard_type": "PPE Violation",
                    "description": "Camera AI detected missing PPE (Hard-hat) on a worker.",
                    "severity": "Critical",
                    "status": "Open",
                    "source": "Camera",
                }
                new_id = add_observation(payload)
                if new_id:
                    st.success(f"✅ Logged observation #{new_id}.")
                    st.toast("Saved PPE violation from camera.", icon="✅")

                    from alerts import send_telegram_alert
                    import datetime
                    msg = (
                        "🚨 *FACTORY EYE ALERT*\n\n"
                        "🛑 PPE Violation Detected!\n"
                        "📍 Source: Live Camera Feed\n"
                        f"⏰ Time: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    )
                    if send_telegram_alert(msg):
                        st.success("📲 Telegram alert sent!")
                    else:
                        st.warning("Telegram alert could not be sent.")
                else:
                    st.error("Database refused the insert.")
            else:
                st.info("No active violation detected. Start the camera and wait for a detection.")
        except Exception:
            st.error("Unexpected error while saving the camera observation.")

    if not st.session_state.cam_streaming:
        frame_slot.info("Camera idle — press **▶ START CAMERA**.")
        return

    # Fragment-based live loop
    try:
        fragment = st.fragment
    except AttributeError:
        fragment = None

    def _render_frame():
        cap = _open_capture_once()
        if cap is None:
            st.error("Webcam device 0 could not be opened.")
            st.session_state.violation_on_screen = False
            return

        ok, frame = cap.read()
        if not ok or frame is None:
            st.session_state.violation_on_screen = False
            frame_slot.warning("Failed to read a frame.")
            return

        # Downscale the frame to reduce CPU load for YOLO and reduce network lag for Streamlit
        frame = cv2.resize(frame, (640, 480))
        h, w = frame.shape[:2]
        violation = False

        if person_model is not None and ppe_model is not None:
            try:
                # Stage 1: Detect persons
                person_results = person_model.predict(frame, verbose=False, conf=0.5)
                persons = person_results[0].boxes.xyxy.cpu().numpy()

                for i, (x1, y1, x2, y2) in enumerate(persons):
                    x1, y1 = int(max(0, x1)), int(max(0, y1))
                    x2, y2 = int(min(w, x2)), int(min(h, y2))

                    # Draw person box (green)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, "Person", (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2, cv2.LINE_AA)

                    # Stage 2: Crop person and detect PPE
                    cropped = frame[y1:y2, x1:x2]
                    if cropped.size == 0:
                        continue

                    ppe_results = ppe_model.predict(cropped, verbose=False, conf=0.4)
                    ppe_boxes = ppe_results[0].boxes
                    detected_ppe = set()

                    if ppe_boxes is not None and len(ppe_boxes):
                        ppe_xyxy = ppe_boxes.xyxy.cpu().numpy()
                        ppe_cls = ppe_boxes.cls.cpu().numpy().astype(int)
                        ppe_conf = ppe_boxes.conf.cpu().numpy()

                        for j in range(len(ppe_xyxy)):
                            px1, py1, px2, py2 = ppe_xyxy[j]
                            # Transform back to full frame coords
                            px1, py1 = int(px1 + x1), int(py1 + y1)
                            px2, py2 = int(px2 + x1), int(py2 + y1)
                            px1, py1 = max(0, px1), max(0, py1)
                            px2, py2 = min(w, px2), min(h, py2)

                            cls_id = int(ppe_cls[j])
                            label = PPE_CLASS_NAMES.get(cls_id, f"class_{cls_id}")
                            detected_ppe.add(label)
                            conf = float(ppe_conf[j])

                            # Draw PPE box (blue/cyan)
                            cv2.rectangle(frame, (px1, py1), (px2, py2), (255, 200, 0), 2)
                            cv2.putText(frame, f"{label} {conf:.0%}", (px1, py1 - 5),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 200, 0), 2, cv2.LINE_AA)

                    # Check compliance: is required PPE missing?
                    missing = REQUIRED_PPE - detected_ppe
                    if missing:
                        violation = True
                        # Draw red violation overlay on this person
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                        cv2.putText(frame, "!! NO HARD-HAT !!", (x1, max(y1 - 30, 20)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3, cv2.LINE_AA)
                    else:
                        cv2.putText(frame, "PPE OK", (x1, max(y1 - 30, 20)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2, cv2.LINE_AA)

            except Exception:
                pass  # Keep showing raw feed if inference fails

        st.session_state.violation_on_screen = bool(violation)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Using st.image instead of HTML base64 brings back the native Fullscreen expander icon
        frame_slot.image(rgb, channels="RGB", use_container_width=True)

    if fragment is not None:
        @fragment(run_every=dt.timedelta(milliseconds=250))
        def _loop():
            _render_frame()
        _loop()
    else:
        st.warning("Upgrade Streamlit (>=1.33) for automatic live refresh; manual refresh below.")
        if st.button("Refresh frame", key="cam_manual_refresh"):
            _render_frame()
