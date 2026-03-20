# TruthLens: Institutional AI Forensic Suite
> The definitive platform for identifying synthetic content across Image, Video, Text, and Documents. Powered by state-of-the-art Transformers and real-time AI assistance.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python) 
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white) 
![HuggingFace](https://img.shields.io/badge/HuggingFace-Transformers-F9AB00?logo=huggingface) 
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?logo=supabase) 
![Google Gemini](https://img.shields.io/badge/Google-Gemini_2.5_Flash-4285F4?logo=google-gemini)

## 👁️ What is TruthLens?
TruthLens is a **High-Fidelity Content Authenticity Scanner** designed for institutional and forensic use. It identifies whether a piece of media was created by a human or synthesized by AI (Deepfakes, LLMs, Generative Models).

### 🌟 Key Features
- **Unrivaled Accuracy**: Migrated to the latest **92.12% accuracy** Vision Transformer models.
- **Multi-Modal Detection**: Support for **Images**, **Videos**, **Text snippets**, and institutional **Documents** (PDF, DOCX, TXT).
- **TruthLens Support Agent**: Integrated real-time AI assistant powered by **Google Gemini 2.5 Flash**.
- **Secure Authentication**: Built-in **OAuth 2.0** (Google & GitHub) and Email Magic Links via Supabase.
- **Institutional 3D Dashboard**: A clean, professional 3D-styled interface providing real-time detection insights.
- **Instant Performance**: Optimized with background model loading—the UI starts in **<1 second** while AI engines warm up quietly in the background.

---

## 🏗️ Technical Architecture

```text
    [ TruthLens Dashboard (Port 8000) ] <--- Auth (Google/GitHub) ---> [ Supabase Auth ]
             |
             v
    [ FastAPI Backend ] -----------------> [ AI Forensic Services ]
             |                                    |
             |                            [ HuggingFace Hub ]
             |                     (RoBERTa, Vision Transformer)
             v                                    |
    [ Supabase PostgreSQL ] <---------------- Result Pipeline
```

---

## 🚀 Getting Started Locally

### 1. Configure Your Credentials
Copy `.env.example` to `.env` and fill in:
- **SUPABASE_URL** & **SUPABASE_KEY** (For database/auth)
- **GEMINI_API_KEY** (For the Support AI)
- **TEXT_MODEL_NAME** & **IMAGE_MODEL_NAME** (Defaults are high-performance)

### 2. Install Development Dependencies
```bash
pip install -r requirements.txt
```

### 3. Launch the Suite
```bash
uvicorn main:app --reload
```
*Access the dashboard at `http://localhost:8000`*

---

## 🎥 Video Detection Strategy
TruthLens uses a sophisticated frame-based detection pipeline:
1. **Dynamic Sampling**: Extracts 1 frame every ~2 seconds (customizable via `VIDEO_FRAME_INTERVAL`).
2. **Deepfake Specialization**: Uses a dedicated model to identify synthetic facial movements and artifacts.
3. **Institutional Aggregation**: Implements a weighted-voting mechanism that averages AI probabilities across sampled frames to ensure high reliability and reduce false positives.

---

## 📚 Global Model Standards

TruthLens uses specifically curated models chosen for their reliability against modern generative AI:

| Purpose | Model ID (Hugging Face) | Accuracy |
| --- | --- | --- |
| **Image/Video** | `prithivMLmods/Deep-Fake-Detector-v2-Model` | **92.12%** |
| **Text/Prose** | `Hello-SimpleAI/chatgpt-detector-roberta` | **High (ChatGPT-Specialized)** |
| **Support AI** | `Gemini 2.5 Flash` | **State-of-the-Art** |

---

## ☁️ Deployment Ready
TruthLens is pre-configured for **Railway.app** or **Docker-native** deployment.
1. The included `Dockerfile` handles all C++ dependencies for OpenCV and LibGL.
2. The `railway.toml` manages the scale and environment lifecycle automatically.

---

## 🛡️ License
TruthLens is designed for forensic and educational purposes. Ensure compliance with local data privacy laws when processing institutional documents.

