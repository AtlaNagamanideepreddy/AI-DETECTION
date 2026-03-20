import os
import requests
import streamlit as st
import datetime
import json

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(
    page_title="AI Content Detector",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------------------------------------------------------
# Custom CSS for Beautiful 3D UI
# -----------------------------------------------------------------------------
def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&family=Outfit:wght@300;400;700;900&display=swap');
        
        /* Modern Dark Background */
        .stApp {
            background-color: #0f1016;
            color: #ffffff;
            font-family: 'Inter', sans-serif;
            background-image: radial-gradient(circle at 15% 50%, rgba(0, 240, 255, 0.05), transparent 25%),
                              radial-gradient(circle at 85% 30%, rgba(255, 0, 60, 0.05), transparent 25%);
        }
        
        /* 3D Button Styling (All Buttons) */
        div.stButton > button {
            background: linear-gradient(135deg, #2a2d3c, #1a1c25);
            color: #fff !important;
            font-size: 1.1rem !important;
            font-family: 'Outfit', sans-serif !important;
            font-weight: 700 !important;
            padding: 12px 24px !important;
            border-radius: 14px !important;
            border: 1px solid rgba(255,255,255,0.05) !important;
            box-shadow: 0 8px 15px rgba(0,0,0,0.4), inset 0 1px 1px rgba(255,255,255,0.1), inset 0 -4px 5px rgba(0,0,0,0.4) !important;
            transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1) !important;
            width: 100% !important;
        }
        div.stButton > button:hover {
            transform: translateY(-4px) translateZ(20px) !important;
            background: linear-gradient(135deg, #373b4d, #212430) !important;
            box-shadow: 0 15px 25px rgba(0,240,255,0.2), inset 0 1px 2px rgba(255,255,255,0.2), inset 0 -4px 5px rgba(0,0,0,0.3) !important;
            border-color: #00f0ff !important;
            color: #00f0ff !important;
        }
        div.stButton > button:active {
            transform: translateY(2px) !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.5), inset 0 3px 6px rgba(0,0,0,0.6) !important;
        }

        /* Primary Button Override */
        div.stButton > button[data-testid="baseButton-primary"] {
            background: linear-gradient(135deg, #00C6FF, #0072FF) !important;
            box-shadow: 0 10px 20px rgba(0, 114, 255, 0.4), inset 0 2px 2px rgba(255,255,255,0.4), inset 0 -4px 5px rgba(0,0,0,0.2) !important;
            border: none !important;
        }
        div.stButton > button[data-testid="baseButton-primary"]:hover {
            background: linear-gradient(135deg, #0072FF, #00C6FF) !important;
            transform: translateY(-5px) !important;
            box-shadow: 0 15px 25px rgba(0, 114, 255, 0.6), inset 0 2px 2px rgba(255,255,255,0.4), inset 0 -4px 5px rgba(0,0,0,0.2) !important;
            color: white !important;
        }

        /* Result Cards */
        .result-card {
            background: linear-gradient(145deg, #1e202e, #13141d);
            border: 1px solid rgba(255,255,255,0.1);
            padding: 40px;
            border-radius: 20px;
            text-align: center;
            box-shadow: 0 30px 60px rgba(0,0,0,0.6), inset 0 2px 2px rgba(255,255,255,0.05);
            animation: slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
            margin-top: 20px;
            margin-bottom: 20px;
        }
        
        @keyframes slideUp {
            from { opacity: 0; transform: translateY(40px) scale(0.95); }
            to { opacity: 1; transform: translateY(0) scale(1); }
        }

        /* Result Badges */
        .badge {
            font-size: 2.8rem;
            font-weight: 900;
            font-family: 'Outfit', sans-serif;
            text-transform: uppercase;
            margin: 15px 0 25px;
            padding: 15px 40px;
            border-radius: 16px;
            display: inline-block;
            letter-spacing: 3px;
            text-shadow: 0 5px 15px rgba(0,0,0,0.5);
            transition: transform 0.3s ease;
        }
        .badge:hover {
            transform: scale(1.05);
        }
        
        .badge.human {
            color: #00ff66;
            background: linear-gradient(145deg, rgba(0,255,102,0.1), rgba(0,77,31,0.3));
            border: 1px solid rgba(0,255,102,0.3);
            box-shadow: 0 15px 35px rgba(0,255,102,0.2), inset 0 2px 2px rgba(0,255,102,0.4);
        }
        
        .badge.ai {
            color: #ff003c;
            background: linear-gradient(145deg, rgba(255,0,60,0.1), rgba(110,0,24,0.3));
            border: 1px solid rgba(255,0,60,0.3);
            box-shadow: 0 15px 35px rgba(255,0,60,0.2), inset 0 2px 2px rgba(255,0,60,0.4);
        }

        /* File Uploader styling */
        [data-testid="stFileUploadDropzone"] {
            background: rgba(15, 16, 22, 0.7) !important;
            border: 2px dashed rgba(255, 255, 255, 0.2) !important;
            border-radius: 20px !important;
            transition: all 0.3s ease !important;
            box-shadow: inset 0 10px 30px rgba(0,0,0,0.5);
        }
        [data-testid="stFileUploadDropzone"]:hover {
            border-color: #00f0ff !important;
            background: rgba(0, 240, 255, 0.05) !important;
        }

        /* Text Area overrides */
        .stTextArea textarea {
            background-color: rgba(15, 16, 22, 0.7) !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 12px !important;
            color: white !important;
            box-shadow: inset 0 5px 15px rgba(0,0,0,0.5) !important;
            padding: 15px !important;
            font-size: 1.1rem !important;
        }
        .stTextArea textarea:focus {
            border-color: #00f0ff !important;
            box-shadow: inset 0 5px 15px rgba(0,0,0,0.5), 0 0 15px rgba(0, 240, 255, 0.2) !important;
        }

        /* Explanation Box */
        .explanation-box {
            background: rgba(0,0,0,0.4);
            padding: 20px;
            border-radius: 12px;
            margin-top: 25px;
            border-left: 4px solid #00C6FF;
            text-align: left;
            color: #b0b7c9;
            font-size: 1.1rem;
            line-height: 1.6;
            box-shadow: inset 0 4px 10px rgba(0,0,0,0.5);
        }
        
        /* Typography overrides */
        h1, h2, h3 {
            font-family: 'Outfit', sans-serif !important;
            letter-spacing: 1px;
        }
        .main-header {
            text-align: center;
            font-family: 'Outfit', sans-serif;
            margin-bottom: 30px;
        }
        .main-header h1 {
            font-size: 4rem;
            font-weight: 900;
            background: -webkit-linear-gradient(45deg, #00f0ff, #0072ff);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
            text-shadow: 0 10px 30px rgba(0,0,0,0.5);
        }
        .main-header p {
            font-size: 1.2rem;
            color: #8b92a5;
        }
        
        /* Sidebar Styling */
        [data-testid="stSidebar"] {
            background-color: rgba(15, 16, 22, 0.95) !important;
            border-right: 1px solid rgba(255,255,255,0.05);
        }
        
        hr {
            border-color: rgba(255,255,255,0.05) !important;
        }
        </style>
    """, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# Reusable UI Components
# -----------------------------------------------------------------------------
def display_result(result_dict: dict):
    """Render the standard detection result using human-readable, highly styled HTML UI."""
    # Ensure any raw dict properties are handled nicely instead of dumping json
    if not isinstance(result_dict, dict):
        st.error("Invalid response received from server. Expected a data dictionary.")
        return

    prediction = result_dict.get("prediction", "Unknown").upper()
    confidence = float(result_dict.get("confidence", 0.0))
    explanation = result_dict.get("explanation", "We analyzed this content using advanced AI algorithms to detect digital tampering, synthetic patterns, or generated artifacts.")

    # Format the results strictly for humans
    is_human = "HUMAN" in prediction or "REAL" in prediction
    badge_class = "human" if is_human else "ai"
    status_text = "Human Crafted" if is_human else ("AI Generated" if "AI" in prediction else prediction)
    highlight_color = "#00ff66" if is_human else "#ff003c"
    
    ai_prob = 1.0 - confidence if is_human else confidence
    human_prob = confidence if is_human else 1.0 - confidence

    html = f"""
    <div class="result-card">
        <h4 style="color: #8b92a5; margin-bottom: 5px; font-weight: 400; text-transform: uppercase; letter-spacing: 2px; font-family: 'Outfit', sans-serif;">Analysis Complete</h4>
        <div class="badge {badge_class}">
            {status_text}
        </div>
        
        <div style="display: flex; justify-content: space-around; margin: 30px 0; background: rgba(0,0,0,0.3); padding: 20px; border-radius: 12px; border: 1px solid rgba(0,240,255,0.2);">
            <div style="text-align: center;">
                <p style="color: #8b92a5; font-size: 0.9rem; margin-bottom: 5px; letter-spacing: 1px;">AI PROBABILITY</p>
                <p style="color: #ff003c; font-size: 1.8rem; font-weight: 900; margin: 0; text-shadow: 0 0 10px rgba(255,0,60,0.5);">{ai_prob:.1%}</p>
            </div>
            <div style="text-align: center;">
                <p style="color: #8b92a5; font-size: 0.9rem; margin-bottom: 5px; letter-spacing: 1px;">HUMAN PROBABILITY</p>
                <p style="color: #00ff66; font-size: 1.8rem; font-weight: 900; margin: 0; text-shadow: 0 0 10px rgba(0,255,102,0.5);">{human_prob:.1%}</p>
            </div>
            <div style="text-align: center;">
                <p style="color: #8b92a5; font-size: 0.9rem; margin-bottom: 5px; letter-spacing: 1px;">DATA INTEGRITY</p>
                <p style="color: #00f0ff; font-size: 1.8rem; font-weight: 900; margin: 0; text-shadow: 0 0 10px rgba(0,240,255,0.5);">SCANNED</p>
            </div>
        </div>

        <h3 style="margin-top: 10px; margin-bottom: 20px; font-family: 'Outfit', sans-serif;">
            Dominant Signal: <span style="color: {highlight_color}; padding-left: 10px;">{confidence:.1%}</span>
        </h3>
        <div style="width: 100%; height: 8px; background: #0a0a0e; border-radius: 5px; margin-bottom: 20px; overflow: hidden; box-shadow: inset 0 2px 5px rgba(0,0,0,0.8);">
            <div style="width: {confidence * 100}%; height: 100%; background: {highlight_color}; box-shadow: 0 0 15px {highlight_color};"></div>
        </div>
        <div class="explanation-box">
            <strong style="color: #fff;">Understanding this result:</strong><br/>
            {explanation}
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_sidebar():
    """Fetch and display the last 5 detections in the sidebar."""
    with st.sidebar:
        st.markdown("<h2 style='text-align: center; color: #fff;'>🕒 Recent History</h2>", unsafe_allow_html=True)
        st.divider()
        
        try:
            response = requests.get(f"{BACKEND_URL}/detections", timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "success":
                records = data.get("data", [])
                
                if not records:
                    st.info("No recent detections found.")
                else:
                    for record in records:
                        with st.container():
                            pred = str(record.get('prediction', 'Unknown')).upper()
                            is_human = "HUMAN" in pred or "REAL" in pred
                            color_emoji = "🟢 " if is_human else "🔴 "
                            human_text = "Human" if is_human else "AI-Generated"
                            
                            st.markdown(f"**{color_emoji} {record.get('file_type', 'File').title()}**")
                            st.markdown(f"Result: `{human_text}`  \nConfidence: **{record.get('confidence', 0):.1%}**")
                            
                            # Render date nicely to users
                            date_str = record.get('created_at')
                            if date_str:
                                try:
                                    dt = datetime.datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                                    st.caption(f"🗓️ {dt.strftime('%B %d, %Y at %I:%M %p')}")
                                except ValueError:
                                    st.caption(date_str)
                            st.divider()
            else:
                st.error("Failed to load history gracefully.")
        except requests.exceptions.RequestException:
            st.warning("⚠️ Backend API is currently unreachable. History is unavailable.")

# -----------------------------------------------------------------------------
# Main Application
# -----------------------------------------------------------------------------
def main():
    inject_custom_css()
    
    st.markdown("""
        <div class="main-header">
            <h1>AI Content Detector</h1>
            <p>Accurately detect whether images, text, or videos are Human-Crafted or AI-Generated</p>
        </div>
    """, unsafe_allow_html=True)

    render_sidebar()

    # Create the Tabs
    tab_image, tab_text, tab_video, tab_document = st.tabs(["🖼️ Image Analysis", "📝 Text Analysis", "🎥 Video Analysis", "📄 Document Analysis"])

    # -------------------------------------------------------------------------
    # Image Tab
    # -------------------------------------------------------------------------
    with tab_image:
        st.markdown("<br/>", unsafe_allow_html=True)
        if "img_key" not in st.session_state:
            st.session_state.img_key = "img_0"

        uploaded_image = st.file_uploader(
            "Select or drag an image to analyze (Max 50MB, JPG/PNG/WEBP)", 
            type=["jpg", "jpeg", "png", "webp"],
            key=st.session_state.img_key
        )

        if uploaded_image is not None:
            col1, col2, col3 = st.columns([1,2,1])
            with col2:
                st.image(uploaded_image, caption="Uploaded Image", use_container_width=True)
            
            st.markdown("<br/>", unsafe_allow_html=True)
            if st.button("🚀 Analyze Image", type="primary"):
                with st.spinner("Processing image through our deep learning models..."):
                    try:
                        files = {"file": (uploaded_image.name, uploaded_image.getvalue(), uploaded_image.type)}
                        res = requests.post(f"{BACKEND_URL}/detect/image", files=files)
                        
                        if res.status_code == 200:
                            st.session_state.last_img_res = res.json()
                        else:
                            st.error(f"Analysis failed.")
                    except requests.exceptions.RequestException as e:
                        st.error("Network issue: Unable to reach the analysis engine.")

            # Display Sticky Result
            if "last_img_res" in st.session_state:
                display_result(st.session_state.last_img_res)
                if st.button("🔄 Scan Another Image", use_container_width=True):
                    del st.session_state["last_img_res"]
                    st.session_state.img_key = "img_" + str(datetime.datetime.now().timestamp())
                    st.rerun()

    # -------------------------------------------------------------------------
    # Text Tab
    # -------------------------------------------------------------------------
    with tab_text:
        st.markdown("<br/>", unsafe_allow_html=True)
        st.markdown("### Paste content to verify its origin")
        if "text_key" not in st.session_state:
            st.session_state.text_key = "text_0"

        text_content = st.text_area(
            "Paste content to verify its origin", 
            height=220, 
            placeholder="E.g., In recent years, artificial intelligence has made significant strides...",
            key=st.session_state.text_key
        )

        st.markdown("<br/>", unsafe_allow_html=True)
        if st.button("🚀 Analyze Text", type="primary"):
            if len(text_content) < 50:
                st.warning("For accurate results, please provide a longer sample (at least 50 characters).")
            else:
                with st.spinner("Analyzing linguistic patterns and semantics..."):
                    try:
                        payload = {"content": text_content}
                        res = requests.post(f"{BACKEND_URL}/detect/text", json=payload)
                        
                        if res.status_code == 200:
                            st.session_state.last_txt_res = res.json()
                        else:
                            st.error(f"Analysis failed.")
                    except requests.exceptions.RequestException as e:
                        st.error("Network issue: Unable to reach the analysis engine.")

        # Display Sticky Result
        if "last_txt_res" in st.session_state:
            display_result(st.session_state.last_txt_res)
            if st.button("🔄 Scan Another Text", use_container_width=True):
                del st.session_state["last_txt_res"]
                st.session_state.text_key = "text_" + str(datetime.datetime.now().timestamp())
                st.rerun()

    # -------------------------------------------------------------------------
    # Video Tab
    # -------------------------------------------------------------------------
    with tab_video:
        st.markdown("<br/>", unsafe_allow_html=True)
        if "vid_key" not in st.session_state:
            st.session_state.vid_key = "vid_0"

        uploaded_video = st.file_uploader(
            "Select or drag a video to analyze (Max 100MB+, MP4/MOV/AVI)", 
            type=["mp4", "avi", "mov"],
            key=st.session_state.vid_key
        )
        
        st.info("💡 **Note:** Video analysis involves extracting multiple frames and running comprehensive computer vision models. This may take up to 30 seconds depending on video length.")

        if uploaded_video is not None:
            col1, col2, col3 = st.columns([1,2,1])
            with col2:
                st.video(uploaded_video)
            
            st.markdown("<br/>", unsafe_allow_html=True)
            if st.button("🚀 Analyze Video Frame-by-Frame", type="primary", key="btn_video"):
                with st.spinner("Extracting frames and processing through the temporal engine..."):
                    try:
                        files = {"file": (uploaded_video.name, uploaded_video.getvalue(), uploaded_video.type)}
                        res = requests.post(f"{BACKEND_URL}/detect/video", files=files)
                        
                        if res.status_code == 200:
                            st.session_state.last_vid_res = res.json()
                        else:
                            st.error(f"Analysis failed.")
                    except requests.exceptions.RequestException as e:
                        st.error("Network issue: Unable to reach the analysis engine.")

            # Display Sticky Result
            if "last_vid_res" in st.session_state:
                display_result(st.session_state.last_vid_res)
                if st.button("🔄 Scan Another Video", use_container_width=True):
                    del st.session_state["last_vid_res"]
                    st.session_state.vid_key = "vid_" + str(datetime.datetime.now().timestamp())
                    st.rerun()

    # -------------------------------------------------------------------------
    # Document Tab
    # -------------------------------------------------------------------------
    with tab_document:
        st.markdown("<br/>", unsafe_allow_html=True)
        if "doc_key" not in st.session_state:
            st.session_state.doc_key = "doc_0"

        uploaded_doc = st.file_uploader(
            "Select or drag a document to analyze (PDF, DOCX, TXT)", 
            type=["pdf", "docx", "txt"],
            key=st.session_state.doc_key
        )
        
        st.info("💡 **Note:** Semantic extraction will parse all readable text out of the document and evaluate its linguistic structures for AI generation footprints.")

        if uploaded_doc is not None:
            st.markdown("<br/>", unsafe_allow_html=True)
            if st.button("🚀 Analyze Document", type="primary", key="btn_doc"):
                with st.spinner("Extracting text and analyzing document semantics..."):
                    try:
                        files = {"file": (uploaded_doc.name, uploaded_doc.getvalue(), uploaded_doc.type)}
                        res = requests.post(f"{BACKEND_URL}/detect/document", files=files)
                        
                        if res.status_code == 200:
                            st.session_state.last_doc_res = res.json()
                        else:
                            try:
                                err_msg = res.json().get("detail", "Unknown server error.")
                            except:
                                err_msg = "Could not parse server error."
                            st.error(f"Analysis failed: {err_msg}")
                    except requests.exceptions.RequestException as e:
                        st.error("Network issue: Unable to reach the analysis engine.")

            # Display Sticky Result
            if "last_doc_res" in st.session_state:
                display_result(st.session_state.last_doc_res)
                if st.button("🔄 Scan Another Document", use_container_width=True):
                    del st.session_state["last_doc_res"]
                    st.session_state.doc_key = "doc_" + str(datetime.datetime.now().timestamp())
                    st.rerun()

if __name__ == "__main__":
    main()

