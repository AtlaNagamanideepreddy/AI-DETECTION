// TruthLens Frontend Logic (Institutional Dashboard)

function switchTab(tabId) {
    // Hide all tabs
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    // Deselect all buttons
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    
    // Activate target
    document.getElementById(tabId).classList.add('active');
    document.querySelector(`[data-tab="${tabId}"]`).classList.add('active');

    // ENSURE workspace is visible (in case we were looking at a previous result)
    document.getElementById('uploadArea').style.display = 'block';
    document.getElementById('resultCard').style.display = 'none';
    document.querySelector('.panels-container').style.display = 'block';
    
    // Update headers
    const texts = {
        'tab-text': { t: "Text Analysis", s: "Paste prose to perform forensic verification against synthetic linguistic models." },
        'tab-image': { t: "Image Forensic", s: "Upload visual assets to perform deep forensic scanning for synthetic content." },
        'tab-video': { t: "Video Scan", s: "Verify video elements for digital manipulation signatures and deepfake traits." },
        'tab-document': { t: "Document Analysis", s: "Upload multi-page documents to perform deep forensic structural audits." },
        'tab-settings': { t: "Configurations", s: "Adjust deep forensic parameters and strictness algorithms." },
        'tab-help': { t: "AI Support Agent", s: "Assisted by contextual intelligence support." }
    };
    document.getElementById('pageTitle').innerText = texts[tabId].t;
    document.getElementById('pageSubtitle').innerText = texts[tabId].s;
}

function showLoading() {
    document.querySelector('.panels-container').style.display = 'none';
    document.getElementById('loadingOverlay').style.display = 'block';
}

function hideLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

function resetUI() {
    // Return to default tab
    switchTab('tab-image');
    
    // Reset file inputs
    const ids = ['imageInput', 'videoInput', 'documentInput', 'textInput'];
    ids.forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
}

function renderResult(data, filename = 'analysis_sample.zip', previewUrl = '') {
    hideLoading();
    document.getElementById('uploadArea').style.display = 'none';
    document.getElementById('resultCard').style.display = 'block';
    
    // Set Preview Data
    const label = document.getElementById('previewLabel');
    const box = document.getElementById('previewBox');
    if (label) label.innerText = "Preview: " + filename;
    if (box) {
        if (previewUrl) {
            box.style.backgroundImage = `url('${previewUrl}')`;
            box.innerHTML = '';
        } else {
            box.style.backgroundImage = 'none';
            box.innerHTML = `<div style="font-size: 3rem; color: #cbd5e1; text-align: center; width: 100%; padding-top: 50px;">📄</div>`;
        }
    }
    
    const predLower = data.prediction.toLowerCase();
    const isReal = predLower.includes("human") || predLower.includes("real");
    const isUncertain = predLower.includes("uncertain") || predLower.includes("unknown");
    const confVal = Math.round(data.confidence * 100);
    
    // Set Badge
    const badge = document.getElementById('resultVerdictBadge');
    if (isUncertain) {
        badge.className = "badge badge-alert";
        badge.style.background = "linear-gradient(135deg, #f59e0b, #d97706)";
        badge.innerText = "⚠️ UNCERTAIN — NEEDS REVIEW";
    } else if (isReal) {
        badge.className = "badge badge-human";
        badge.style.background = "";
        badge.innerText = "✓ INSTITUTIONAL VERIFIED";
    } else {
        badge.className = "badge badge-alert";
        badge.style.background = "";
        badge.innerText = "⚠️ AI-GENERATED";
    }

    // Set Confidence Ring
    document.getElementById('confidenceVal').textContent = confVal + "%";
    document.getElementById('confidenceRing').setAttribute('stroke-dasharray', `${confVal}, 100`);
    
    // Set text explanation
    document.getElementById('resultExplanation').innerText = data.explanation;
    
    // Specific Findings
    const aiScore = isReal ? (100 - confVal) : confVal;
    const humScore = isReal ? confVal : (100 - confVal);
    
    document.getElementById('findingAiHtml').innerText = `Detected ${aiScore}% alignment with generative or synthetic anomalies.`;
    document.getElementById('findingHumanHtml').innerText = `Analyzed ${humScore}% organic authenticity signature across the dataset.`;
}

function handleError(err) {
    hideLoading();
    alert("Analysis Failed: " + err.message);
    resetUI();
}

// ----------------------------------------------------
// Event Listeners for File Uploads
// ----------------------------------------------------

['imageInput', 'videoInput', 'documentInput'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    
    el.addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        
        let endpoint = "/detect/image";
        if (id === 'videoInput') endpoint = "/detect/video";
        if (id === 'documentInput') endpoint = "/detect/document";

        // Generate Preview
        let previewUrl = '';
        if (file.type.startsWith('image/')) {
            previewUrl = URL.createObjectURL(file);
        }

        showLoading();
        try {
            const formData = new FormData();
            formData.append("file", file);
            
            const res = await fetch(endpoint, { method: 'POST', body: formData });
            if (!res.ok) throw new Error(await res.text());
            
            renderResult(await res.json(), file.name, previewUrl);
        } catch (err) { handleError(err); }
    });
});

document.getElementById('btn-analyze-text').addEventListener('click', async () => {
    const text = document.getElementById('textInput').value;
    if (text.length < 50) {
        alert("Text must be at least 50 characters.");
        return;
    }
    showLoading();
    try {
        const res = await fetch("/detect/text", {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content: text })
        });
        if (!res.ok) throw new Error(await res.text());
        renderResult(await res.json(), "text_snippet.txt", "");
    } catch (err) { handleError(err); }
});

// ----------------------------------------------------
// Chat Interface for Gemini 2.5 Flash
// ----------------------------------------------------
async function sendChatMessage() {
    const inputEl = document.getElementById('chatInput');
    const msg = inputEl.value.trim();
    if (!msg) return;
    
    // Setup UI
    inputEl.value = '';
    const chatWin = document.getElementById('chat-window');
    
    // Append User Message
    const userDiv = document.createElement('div');
    userDiv.style.cssText = 'background: #3b3bff; color: white; padding: 12px 16px; border-radius: 8px; align-self: flex-end; max-width: 80%;';
    userDiv.innerHTML = `<b>You:</b> ${msg}`;
    chatWin.appendChild(userDiv);
    
    // Add Thinking...
    const botDiv = document.createElement('div');
    botDiv.style.cssText = 'background: #f1f5f9; padding: 12px 16px; border-radius: 8px; align-self: flex-start; max-width: 80%;';
    botDiv.innerHTML = `<i>TruthLens is thinking...</i>`;
    chatWin.appendChild(botDiv);
    chatWin.scrollTop = chatWin.scrollHeight;
    
    try {
        const res = await fetch("/support/chat", {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: msg })
        });
        if (!res.ok) {
            let errText = await res.text();
            try { errText = JSON.parse(errText).detail || errText; } catch(e){}
            throw new Error(errText);
        }
        
        const data = await res.json();
        // Use regex to roughly format bold markdown to HTML
        let formatted = data.reply.replace(/\*\*(.*?)\*\*/g, '<b>$1</b>');
        formatted = formatted.replace(/\*(.*?)\*/g, '<i>$1</i>');
        formatted = formatted.replace(/\n/g, '<br/>');
        
        botDiv.innerHTML = `<b>TruthLens Support:</b><br/>${formatted}`;
    } catch (err) {
        botDiv.innerHTML = `<span style="color: red;"><b>System Error:</b> ${err.message}</span>`;
    }
    chatWin.scrollTop = chatWin.scrollHeight;
}
