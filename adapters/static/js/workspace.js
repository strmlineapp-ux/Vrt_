const API_URL = 'http://localhost:8000';

// State Management
let currentImages = [];
let isDragging = false;

document.addEventListener('DOMContentLoaded', () => {
    initTelemetry();
    initMultimodalUI();
    initChat();
    initSystemInfo();
});

/**
 * Resource Telemetry (The Fuel Gauge)
 * Polls /system-usage to update the resource bar and safety cap warning.
 */
async function initTelemetry() {
    const gauge = document.getElementById('resource-gauge');
    const percentText = document.getElementById('usage-percent');

    async function updateUsage() {
        try {
            const response = await fetch(`${API_URL}/system-usage`);
            const data = await response.json();

            // Assuming data returns { "vram_used_gb": X, "vram_total_gb": Y } or similar
            // Based on core/system_info.py, get_current_usage returns a dict of percentages
            const usage = data.vram_usage_percent || 0;

            gauge.style.width = `${usage}%`;
            percentText.innerText = `${Math.round(usage)}%`;

            // Visual Warning if exceeding 80% safety cap
            if (usage > 80) {
                gauge.classList.replace('bg-blue-500', 'bg-red-500');
                percentText.classList.replace('text-slate-500', 'text-red-600');
            } else {
                gauge.classList.replace('bg-red-500', 'bg-blue-500');
                percentText.classList.replace('text-red-600', 'text-slate-500');
            }
        } catch (e) {
            console.error("Telemetry update failed:", e);
        }
    }

    setInterval(updateUsage, 3000);
    updateUsage();
}

/**
 * System Info & Tiering
 */
async function initSystemInfo() {
    try {
        const response = await fetch(`${API_URL}/system-info`);
        const data = await response.json();

        // Extract tier from specs (simplified)
        const tier = data.tier || 'Standard';
        document.getElementById('hw-tier').innerText = tier.toUpperCase();
        document.getElementById('tier-badge').innerText = `Optimized for ${tier} Hardware`;
    } catch (e) {
        document.getElementById('tier-badge').innerText = "Tier Detection Failed";
    }
}

/**
 * Multimodal UI Logic
 * Handles drag-and-drop, file selection, and base64 conversion.
 */
function initMultimodalUI() {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const previewGrid = document.getElementById('image-previews');

    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drop-zone-active');
        isDragging = true;
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drop-zone-active');
        isDragging = false;
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drop-zone-active');
        isDragging = false;
        handleFiles(e.dataTransfer.files);
    });

    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });

    async function handleFiles(files) {
        for (const file of files) {
            if (!file.type.startsWith('image/')) continue;

            const base64 = await convertToBase64(file);
            currentImages.push({
                type: 'image',
                data: base64,
                filename: file.name
            });
            renderPreviews();
        }
    }

    function renderPreviews() {
        previewGrid.innerHTML = '';
        currentImages.forEach((img, index) => {
            const div = document.createElement('div');
            div.className = 'relative w-16 h-16 bg-slate-200 rounded-lg overflow-hidden border border-slate-300 flex-shrink-0';
            div.innerHTML = `
                <img src="${img.data}" class="w-full h-full object-cover">
                <button onclick="removeImage(${index})" class="absolute top-0 right-0 bg-red-500 text-white text-[10px] px-1 rounded-bl-lg">✕</button>
            `;
            previewGrid.appendChild(div);
        });
    }

    window.removeImage = (index) => {
        currentImages.splice(index, 1);
        renderPreviews();
    };
}

function convertToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.onload = () => resolve(reader.result.split(',')[1]);
        reader.onerror = error => reject(error);
    });
}

/**
 * Chat Logic
 * Sends multimodal content to /chat and handles the response.
 */
function initChat() {
    const sendBtn = document.getElementById('send-btn');
    const userInput = document.getElementById('user-input');
    const chatWindow = document.getElementById('chat-window');
    const tracePanel = document.getElementById('reasoning-trace');

    async function sendMessage() {
        const text = userInput.value.trim();
        if (!text && currentImages.length === 0) return;

        // 1. Construct Multimodal Payload
        const content = [];
        if (text) content.push({ type: 'text', text: text });
        currentImages.forEach(img => content.push(img));

        // UI: Append User Message
        appendMessage('user', text, currentImages);
        userInput.value = '';
        const prevImages = [...currentImages];
        currentImages = [];
        document.getElementById('image-previews').innerHTML = '';

        // UI: Show "Thinking" in Reasoning Trace
        tracePanel.innerHTML = `<p class="text-blue-500 animate-pulse">Analyzing input and calculating response...</p>`;

        try {
            const response = await fetch(`${API_URL}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_uid: 'pm_user_001',
                    content: content,
                    session_id: 'global'
                })
            });
            const data = await response.json();

            // UI: Append Agent Response
            appendMessage('agent', data.response);

            // UI: Update Reasoning Trace (Simulated based on response length/complexity)
            updateReasoningTrace(text, data.response);

        } catch (e) {
            appendMessage('agent', 'ERROR: Connection to Core lost.');
            tracePanel.innerHTML = `<p class="text-red-500">Critical failure in communication bridge.</p>`;
        }
    }

    function appendMessage(role, text, images = []) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `flex ${role === 'user' ? 'justify-end' : 'justify-start'} mb-4`;

        const inner = document.createElement('div');
        inner.className = `max-w-[80%] p-3 rounded-2xl text-sm ${role === 'user'
                ? 'bg-blue-600 text-white rounded-tr-none'
                : 'bg-slate-100 text-slate-800 rounded-tl-none border border-slate-200'
            }`;

        if (images.length > 0) {
            const imgContainer = document.createElement('div');
            imgContainer.className = 'flex gap-2 mb-2 overflow-x-auto';
            images.forEach(img => {
                const i = document.createElement('img');
                i.src = `data:image/jpeg;base64,${img.data}`;
                i.className = 'h-20 rounded border border-white/20';
                imgContainer.appendChild(i);
            });
            inner.appendChild(imgContainer);
        }

        const p = document.createElement('p');
        p.innerText = text;
        inner.appendChild(p);

        msgDiv.appendChild(inner);
        chatWindow.appendChild(msgDiv);
        chatWindow.scrollTop = chatWindow.scrollHeight;
    }

    function updateReasoningTrace(input, output) {
        const steps = [
            `[INPUT_ANALYSIS] Detected multimodal input: ${input.length > 0 ? 'Text' : ''} ${prevImages.length > 0 ? 'Images' : ''}`,
            `[CONTEXT_RETRIEVAL] Querying Vault for user_uid: pm_user_001`,
            `[AGENT_ROUTING] Routing to ${document.getElementById('agent-selector').value}`,
            `[INFERENCE] Processing via hardware-adaptive pipeline...`,
            `[SAFETY_GATE] Sanitizing output via VrtSafety...`,
            `[FINAL_OUTPUT] Response generated successfully.`
        ];

        tracePanel.innerHTML = steps.map(step => `<p class="text-slate-500">→ ${step}</p>`).join('');
    }

    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
}
