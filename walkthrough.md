# AI Overwatch: Architecture & Philosophy Walkthrough
*(An Engineering Deep-Dive into High-Fidelity Content Authenticity)*

When we set out to build this project, the goal wasn't just to write another script that calls an API. The internet is rapidly filling with synthetic content—midjourney generations, ChatGPT text, AI-spliced video frames—and it's getting harder by the day to trust what we see. We needed a system that doesn't just evaluate data, but *feels* like a serious forensic tool while remaining incredibly fast and scalable.

This walkthrough is designed to give you the absolute core of what this project is, how the pieces fit together under the hood, and why we made the architectural choices we did. Think of this as a mix between a technical spec and an engineering manifesto.

---

## 1. The Core Philosophy
Most AI detectors fail because they are either too slow (bloated backends) or have terrible, unreadable UI (raw JSON outputs that humans can't parse easily). Our approach tackles both ends of the spectrum:
1. **The Backend Engine:** Needs to be asynchronously fast and modular. We chose **FastAPI**.
2. **The Perception Layer:** Needs to use state-of-the-art transformers but run smoothly without heavy local GPU setups. We integrated specific HuggingFace models.
3. **The User Experience:** It shouldn't look like a boring spreadsheet. It needs to look like a cybernetic HUD—a dashboard that physically reacts to the data it's analyzing.

---

## 2. The Cognitive Engine (Backend)
At the heart of the system is `main.py`, our FastAPI server. 

### Why FastAPI?
We knew we had to handle large payloads—especially video files and high-resolution images. FastAPI handles multipart form data natively and uses ASGI, meaning we can process multiple uploads concurrently without blocking the server. 

When the server boots up, we trigger an `@asynccontextmanager` called `lifespan`. This is a massive performance hack. Instead of loading the massive HuggingFace models *when* the user clicks "Analyze" (which would take 5-10 seconds of pure loading time), the lifespan function pre-warms the models in memory (`services.image_service.warm_up()`). The moment the user hits the endpoint, the AI is already awake and waiting.

### The Routing Structure
We split the logic cleanly to keep the codebase from getting historically messy:
- `/detect/image`: Takes an image, streams it into memory, converts it to a PIL image, and passes it through the `umm-maybe/AI-image-detector` pipeline.
- `/detect/text`: Takes JSON, checks length constraints (to avoid false positives on short sentences), and runs it through `roberta-base-openai-detector` which looks for predictable synthetic semantic structures.
- `/detect/video`: Video is tricky because AI can't just "watch" a video in one go. Our backend uses `OpenCV` to dynamically extract frames at a set `VIDEO_FRAME_INTERVAL`. It essentially creates a flipbook of the video, analyzes the individual frames through the image model, and averages the authenticity score to render a verdict.

---

## 3. The Database (Supabase)
Every forensic scan is important. We integrated Supabase (PostgreSQL) using the `utils/database.py` handler. 

Whenever an analysis concludes, the exact matrix of what happened—what file type was scanned, the confidence score, and the final prediction—is silently pushed to Supabase. We do this asynchronously so the user never has to wait for the database write to finish before they get their results.

*Security Note:* Connection strings are never hardcoded. They live strictly in the `.env` file to ensure the repository remains publicly safe.

---

## 4. The Presentation Layer (UI/UX)
This is where the project really separates itself from ordinary GitHub repos. 
We built **two different frontends** to serve different types of users.

### The Primary UI: The 3D Forensics HUD (Port 8000)
Served directly by FastAPI’s `StaticFiles` from the `/static/` folder, this is the flagship experience. 
I didn't want users looking at a boring white webpage. I wrote a custom Glassmorphic CSS architecture (`style.css`) that mimics a high-end security terminal. 

- **The Aesthetics:** Dark radial gradients (`#0f1016`), neon-blue grid lines, and intense drop shadows (`translateZ(20px)`). 
- **The Psychology:** When a user uploads a file, they aren't just given a "Score: 90%". The Javascript triggers a delayed slide-up animation. We separated the score into an **"AI-GENERATED PROBABILITY"** and a **"HUMAN AUTHENTICITY SCORE"**. Active, CSS-animated scanlines and sine waves run infinitely in the background of the data cards to simulate live data decryption. It makes the act of detecting AI feel engaging and consequential.

### The Secondary UI: Streamlit Dashboard (Port 8501)
For the python purists and data analysts, we retained a heavily customized Streamlit dashboard (`frontend/app.py`). Streamlit is notoriously difficult to style, so we wrote an `inject_custom_css()` function that violently overrides Streamlit's default components. We forced it to render glowing badges, 3D buttons that actually depress when clicked, and formatted the history sidebar to fetch the latest Supabase records directly from the FastAPI backend.

---

## 5. Deployment Architecture
We engineered this specifically to drop into a CI/CD pipeline.
Included in the repo is a fully qualified `Dockerfile` that automatically handles the headache of installing `libglib2.0` and `OpenCV` C++ dependencies over a slim python image. 

Tying it together is the `deploy.yml` GitHub action. The moment we push code to the `main` branch, the pipeline automatically checks out the code, boots up Python 3.11, installs the required dependencies, and runs the entire PyTest suite (located in `/tests/`). If the code is stable, it's immediately ready for Railway, Render, or AWS.

## Conclusion
This wasn't just about calling a HuggingFace pipeline. It was about wrapping complex, heavy AI processing in a lightweight, lightning-fast backend, and presenting it to the user in an interface that feels like the future. The separation of concerns (FastAPI backend -> abstracted services -> dual-layered custom frontends) means this project can scale infinitely without collapsing under technical debt.

Feel free to break it apart, fork it, and modify the models. You now have the absolute blueprint.
