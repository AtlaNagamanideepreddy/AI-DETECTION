# TruthLens: Architecture & Forensic Science Walkthrough
*(The Engineering Blueprint for the TruthLens High-Fidelity Suite)*

TruthLens is a high-fidelity forensic platform engineered to address the rising tide of synthetic content. This walkthrough defines the exact models, logic, and infrastructure that power our AI Detection capabilities.

---

## 1. The Core AI Engine: HuggingFace Integration
TruthLens utilizes specific, state-of-the-art transformers from the HuggingFace Hub, chosen for their accuracy against modern generative models (like Midjourney, ChatGPT-4o, and Sora).

### 👁️ Image & Video Forensic
*   **Model ID**: [`prithivMLmods/Deep-Fake-Detector-v2-Model`](https://huggingface.co/prithivMLmods/Deep-Fake-Detector-v2-Model)
*   **Purpose**: This is our flagship Vision Transformer (ViT). It is specifically trained to recognize the "frequency artifacts" and "pixel-level inconsistencies" left behind by nearly all major AI image generators.
*   **Accuracy**: **92.12%** on benchmark datasets.
*   **Video Integration**: For video files, TruthLens uses `OpenCV` to extract keyframes at regular intervals. Each frame is passed individually to the ViT model above; the system then calculates a weighted average of these frame-level scores to render a final video authenticity verdict.

### 📝 Text & Document Forensic
*   **Model ID**: [`Hello-SimpleAI/chatgpt-detector-roberta`](https://huggingface.co/Hello-SimpleAI/chatgpt-detector-roberta)
*   **Purpose**: This model is a specialized RoBERTa classifier designed to identify text that has been "humanised" or prompt-engineered to bypass basic detection. It looks for linguistic "perplexity" and "burstiness" signatures typical of LLM outputs.
*   **Accuracy**: High-performance specifically against **ChatGPT/Claude** prose.
*   **Document Analysis**: TruthLens includes a dedicated parser for **PDF, DOCX, and TXT** files. It extracts raw text streams, cleanses them of structural noise, and passes them to the RoBERTa classifier for deeper semantic auditing.

---

## 2. Advanced AI Support (Google Gemini)
TruthLens features a built-in **AI Support Agent** running natively on **Google Gemini 2.5 Flash**. 

- **Purpose**: To provide real-time technical context for forensic reports, assist with suite configuration, and clarify complex AI detection results for the analyst.
- **Persona**: Fine-tuned as a *TruthLens Forensic Suite Technical Assistant*. 
- **Privacy**: The agent processes user questions via a secure backend bridge (`/support/chat`) to protect analyst credentials and prevent direct API exposures.

---

## 3. Backend Architecture: FastAPI & Lifespan
At the heart of TruthLens is a **FastAPI** server that manages high-memory AI pipelines with zero-lag performance using two critical engineering choices:

1.  **The Background Warm-Up**: TruthLens handles high-memory transformers using `asyncio.create_task` and `asyncio.to_thread`. This allows the server to serve the static dashboard **instantly** (<1 second) while the AI models load quietly in a background thread. This eliminates the "frozen startup" common in AI applications.
2.  **Asynchronous I/O**: We use `aiofiles` and `multipart` streaming to handle large 100MB videos and high-res images without blocking other analysts who are currently using the platform.

---

## 4. Secure Authentication & Data Persistence
TruthLens is built for institutional auditability:
*   **Auth Layer**: Integrated **OAuth 2.0 (Google, GitHub)** and **Magic Link OTP** login portal via Supabase Auth.
*   **Persistence**: Every verdict—including the prediction, confidence score, and forensic explanation—is logged to **Supabase (PostgreSQL)**. 
*   **RLS Security**: We use Row Level Security to ensure that detection data is securely sequestered based on your organizational policy.

---

## 5. UI/UX: TruthLens Institutional Dashboard
We moved away from generic "HUD" designs to create the **TruthLens Institutional Theme**:
- **Clean Aesthetic**: A high-clarity, white-and-blue interface that prioritizes forensic data readability.
- **Zero-Latency Response**: The UI is built with Vanilla JS to minimize overhead and uses CSS transitions for buttery-smooth tab switching.
- **Real-Time Previews**: When an asset is uploaded, the browser uses `URL.createObjectURL` to show the analyst exactly what is being scanned, while the backend processes the heavy math in the background.

---

## Conclusion
TruthLens is not just a collection of scripts; it is a unified, secure, and high-performance toolkit for the modern forensic analyst. By combining the precision of Vision Transformers with the conversational power of Gemini, we provide a 360-degree view of content authenticity. 
