/* ==================================================
   API INTEGRATION & DOM LOGIC
   ================================================== */
   
   // --- Tab Switching Logic ---
   const tabBtns = document.querySelectorAll('.tab-btn');
   const tabPanels = document.querySelectorAll('.tab-panel');
   
   tabBtns.forEach(btn => {
       btn.addEventListener('click', () => {
           // Remove active from all
           tabBtns.forEach(b => b.classList.remove('active'));
           tabPanels.forEach(p => p.classList.remove('active'));
   
           // Add active to clicked
           btn.classList.add('active');
           const target = btn.getAttribute('data-tab');
           document.getElementById(target).classList.add('active');
       });
   });
   
   // --- Elements ---
   const loadingOverlay = document.getElementById('loadingOverlay');
   const resultOverlay = document.getElementById('resultCard');
   const resultVerdict = document.getElementById('resultVerdict');
   const resultProgress = document.getElementById('resultProgress');
   const resultConfidence = document.getElementById('resultConfidence');
   const resultExplanation = document.getElementById('resultExplanation');
   
   // --- Network Helpers ---
   const showLoading = () => {
       loadingOverlay.style.display = 'flex';
       loadingOverlay.style.opacity = '1';
   };
   
   const hideLoading = () => {
       loadingOverlay.style.opacity = '0';
       setTimeout(() => loadingOverlay.style.display = 'none', 400);
   };
   
   const resetUI = () => {
       resultOverlay.classList.remove('show');
       setTimeout(() => {
           resultOverlay.style.display = 'none';
           resultProgress.style.width = '0%';
       }, 500);
       document.getElementById('imageInput').value = "";
       document.getElementById('videoInput').value = "";
   };
   
   const renderResult = (data) => {
       hideLoading();
       
       const pred = data.prediction.toLowerCase();
       const isReal = pred.includes("human") || pred.includes("real");
       
       // Build Dynamic Badge
       const badgeClass = isReal ? 'badge-real' : 'badge-ai';
       const displayPred = isReal ? 'HUMAN CREATED' : 'AI GENERATED';
       
       resultVerdict.innerHTML = `<div class="badge-3d ${badgeClass}">${displayPred}</div>`;
       
       // Handle Progress Bar
       const confPct = (data.confidence * 100).toFixed(1);
       resultExplanation.innerText = data.explanation;
       
       // Populate deep forensics explicitly
       const aiProb = isReal ? (100 - parseFloat(confPct)).toFixed(1) : confPct;
       const humanProb = isReal ? confPct : (100 - parseFloat(confPct)).toFixed(1);
       
       document.getElementById('metricAi').innerText = aiProb;
       document.getElementById('metricHuman').innerText = humanProb;
       
       // Animate interior HUD graphs
       setTimeout(() => {
           document.getElementById('graphAi').style.width = aiProb + '%';
           document.getElementById('graphHuman').style.width = humanProb + '%';
       }, 100);
       
       // Colorize progress bar based on verdict
       resultProgress.style.background = isReal 
           ? 'linear-gradient(90deg, #00ff66, #00b347)' 
           : 'linear-gradient(90deg, #ff003c, #b3002a)';
       resultProgress.style.boxShadow = isReal
           ? '0 0 15px rgba(0,255,102,0.5)'
           : '0 0 15px rgba(255,0,60,0.5)';
   
       // Show overlay
       resultOverlay.style.display = 'flex';
       // Slight delay to trigger CSS transition
       setTimeout(() => {
           resultOverlay.classList.add('show');
           resultProgress.style.width = `${confPct}%`;
       }, 50);
   };
   
   const handleError = (err) => {
       hideLoading();
       alert("Error analyzing content: " + err);
   };
   
   // --- Event Listeners ---
   
   // 1. IMAGE UPLOAD
   document.getElementById('imageInput').addEventListener('change', async (e) => {
       const file = e.target.files[0];
       if (!file) return;
       showLoading();
       try {
           const formData = new FormData();
           formData.append("file", file);
           
           const res = await fetch("/detect/image", { method: 'POST', body: formData });
           if (!res.ok) throw new Error(await res.text());
           
           renderResult(await res.json());
       } catch (err) { handleError(err); }
   });
   
   // 2. VIDEO UPLOAD
   document.getElementById('videoInput').addEventListener('change', async (e) => {
       const file = e.target.files[0];
       if (!file) return;
       showLoading();
       try {
           const formData = new FormData();
           formData.append("file", file);
           
           const res = await fetch("/detect/video", { method: 'POST', body: formData });
           if (!res.ok) throw new Error(await res.text());
           
           renderResult(await res.json());
       } catch (err) { handleError(err); }
   });
   
   // 3. TEXT UPLOAD
   document.getElementById('btn-analyze-text').addEventListener('click', async () => {
       const text = document.getElementById('textInput').value;
       if (text.length < 50) {
           alert("Text must be at least 50 characters!");
           return;
       }
       showLoading();
       try {
           const res = await fetch("/detect/text", { 
               method: 'POST', 
               headers: { "Content-Type": "application/json" },
               body: JSON.stringify({ content: text })
           });
           if (!res.ok) throw new Error(await res.text());
           
           renderResult(await res.json());
       } catch (err) { handleError(err); }
   });
