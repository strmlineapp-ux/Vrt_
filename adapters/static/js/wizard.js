const API_URL = 'http://localhost:8000';
const logContainer = document.getElementById('logs');
let selectedProvider = 'llama_cpp';

function closeWizard() {
    document.getElementById('setup-wizard').classList.add('hidden');
}

function nextStep(step) {
    document.querySelectorAll('.wizard-step').forEach(el => el.classList.add('hidden'));
    document.getElementById(`step-${step}`).classList.remove('hidden');

    if (step === 4) {
        populateModelCurator();
    }
    if (step === 5) {
        updateActivationState();
    }
}

async function selectProvider(provider) {
    selectedProvider = provider;

    // Update UI selection
    document.getElementById('prov-llama_cpp').className = 'p-4 border-2 rounded-xl transition-all ' + (provider === 'llama_cpp' ? 'border-blue-500 bg-blue-50' : 'border-gray-200 bg-white');
    document.getElementById('prov-ollama').className = 'p-4 border-2 rounded-xl transition-all ' + (provider === 'ollama' ? 'border-blue-500 bg-blue-50' : 'border-gray-200 bg-white');

    document.getElementById('engine-actions').classList.remove('hidden');
    addLog(`Provider switched to ${provider}. Checking lifecycle...`);

    try {
        const response = await fetch(`${API_URL}/setup/engines`);
        const data = await response.json();
        const engine = data.engines ? data.engines[provider] : null;

        const provBtn = document.getElementById('provision-btn');
        const reinstallBtn = document.getElementById('reinstall-btn');

        if (engine && engine.state === 'installed') {
            provBtn.textContent = engine.needs_update ? `Update to ${engine.latest}` : 'Reinstall (Factory)';
            provBtn.className = 'flex-1 py-2 bg-blue-600 text-white rounded-lg text-xs font-bold hover:bg-blue-700 transition-colors';
            reinstallBtn.classList.remove('hidden');
            addLog(`Engine ${provider} is installed (v${engine.version}). ${engine.needs_update ? 'Update available!' : 'Up to date.'}`);
        } else {
            provBtn.textContent = 'Install Engine';
            provBtn.className = 'flex-1 py-2 bg-gray-200 text-gray-700 rounded-lg text-xs font-bold hover:bg-gray-300 transition-colors';
            reinstallBtn.classList.add('hidden');
            addLog(`Engine ${provider} is missing.`);
        }

        // Update the status indicator in the UI
        const statusId = provider === 'llama_cpp' ? 'status-llama-server' : 'status-ollama';
        const statusEl = document.getElementById(statusId);
        if (statusEl) {
            const isInstalled = engine && engine.state === 'installed';
            statusEl.textContent = isInstalled ? '✅ Installed' : '❌ Missing';
            statusEl.className = `text-[10px] ${isInstalled ? 'text-green-600' : 'text-red-400'}`;
        }
    } catch (e) {
        addLog(`Error checking engine status: ${e.message}`);
    }
}

async function verifyHfToken() {
    const tokenInput = document.getElementById('hf-token');
    const token = tokenInput.value.trim();
    const btn = document.getElementById('verify-token-btn');

    if (!token) return addLog('Please enter a Hugging Face token.');

    btn.disabled = true;
    btn.textContent = 'Verifying...';
    addLog('Verifying HF token with Cloud Scout...');

    try {
        const response = await fetch(`${API_URL}/setup/verify-hf-token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token: token })
        });
        const data = await response.json();

        if (data.status === 'success') {
            addLog(`Token verified! ${data.message}`);
            tokenInput.className = 'flex-1 mr-2 p-2 border-2 border-green-500 bg-green-50 rounded-lg text-xs shadow-sm';

            const feedback = document.getElementById('token-feedback');
            feedback.innerHTML = '<span class="text-green-600 font-bold">✅ Token Verified: SOTA Scout Active</span>';
            feedback.className = 'text-[10px] text-center font-bold text-green-600 transition-all duration-300';

            const nextBtn = document.getElementById('token-next-btn');
            if (nextBtn) {
                nextBtn.classList.remove('hidden');
                nextBtn.className = 'flex-1 py-3 bg-green-600 text-white rounded-xl font-bold hover:bg-green-700 transition-all duration-500 shadow-lg ring-2 ring-green-300';

                // Background Scouting: Start the brain working immediately
                populateModelCurator();
            }
        } else {
            addLog(`Token verification failed: ${data.message}`);
            tokenInput.className = 'flex-1 mr-2 p-2 border-2 border-red-500 bg-red-50 rounded-lg text-xs';

            const feedback = document.getElementById('token-feedback');
            feedback.innerHTML = '<span class="text-red-600 font-bold">❌ Invalid Token: Cloud Scout Offline</span>';
            feedback.className = 'text-[10px] text-center font-bold text-red-600 transition-all duration-300';
        }
    } catch (e) {
        addLog(`Verification error: ${e.message}`);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Verify';
    }
}

async function provisionEngine(force = false) {
    addLog(`${force ? 'Force reinstalling' : 'Provisioning'} ${selectedProvider}...`);
    try {
        const response = await fetch(`${API_URL}/setup/provision`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ engine: selectedProvider, force: force })
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog(`Successfully provisioned ${selectedProvider}: ${data.message}`);
            await selectProvider(selectedProvider); // Refresh state
        } else {
            addLog(`Provisioning failed: ${data.message}`);
        }
    } catch (e) {
        addLog(`Provisioning error: ${e.message}`);
    }
}

async function warmupEngine() {
    addLog(`Warming up ${selectedProvider}...`);
    addLog(`Note: Large context windows (131k+) may take longer to initialize. Please wait...`);
    try {
        const response = await fetch(`${API_URL}/setup/warmup`, {
            method: 'POST',
            headers: { 'Content-Hype': 'application/json' },
            body: JSON.stringify({ provider: selectedProvider })
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog(`Warm-up successful: ${data.message}`);
            // Enable Step 2 Next Button
            const s2Next = document.getElementById('step2-next-btn');
            if (s2Next) {
                s2Next.disabled = false;
                s2Next.className = 'w-full py-3 vrt-glacier text-white rounded-xl font-bold hover:opacity-90 transition-opacity';
            }
        } else {
            addLog(`Warm-up failed: ${data.message}`);
        }
    } catch (e) {
        addLog(`Warm-up error: ${e.message}`);
    }
}

async function populateModelCurator() {
    const curator = document.getElementById('model-curator');
    const loader = document.getElementById('curator-loading');
    if (loader) loader.classList.remove('hidden');

    try {
        const response = await fetch(`${API_URL}/setup/catalog?engine=${selectedProvider}`);
        const data = await response.json();

        if (data.status !== 'success') throw new Error(data.detail || 'Catalog fetch failed');

        // Update Oracle Disclaimer
        const disclaimerEl = document.getElementById('oracle-disclaimer');
        if (disclaimerEl && data.disclaimer) {
            disclaimerEl.textContent = data.disclaimer;
        }

        curator.innerHTML = '';

        // 1. Resident Models
        const resGroup = document.createElement('optgroup');
        resGroup.label = 'Resident Models';
        if (data.resident && data.resident.length > 0) {
            data.resident.forEach(m => {
                const opt = document.createElement('option');
                opt.value = JSON.stringify({ type: 'resident', model: m.name });
                opt.textContent = `[Resident] ${m.name}`;
                resGroup.appendChild(opt);
            });
        } else {
            const opt = document.createElement('option');
            opt.disabled = true;
            opt.textContent = 'No resident models found';
            resGroup.appendChild(opt);
        }
        curator.appendChild(resGroup);

        // 2. SOTA Models (The Oracle)
        const sotaGroup = document.createElement('optgroup');
        sotaGroup.label = 'SOTA Models (Oracle)';
        if (data.sota && data.sota.length > 0) {
            const intelChamp = data.sota.reduce((prev, curr) => (prev.intelligence_score > curr.intelligence_score) ? prev : curr);
            const speedChamp = data.sota.reduce((prev, curr) => (prev.speed_score > curr.speed_score) ? prev : curr);

            data.sota.forEach(s => {
                // UI Guard: Hide models with 0 or null scores to eliminate "Ghost Scores"
                if (!s.intelligence_score || s.intelligence_score === 0 && (!s.speed_score || s.speed_score === 0)) {
                    return;
                }

                const opt = document.createElement('option');
                opt.value = JSON.stringify({
                    type: 'sota',
                    name: s.name,
                    repo: s.repo_id,
                    file: s.filename,
                    size: s.size_gb
                });

                let badge = '';
                if (s.name === intelChamp.name) badge = '🏆 Intelligence Champion: ';
                else if (s.name === speedChamp.name) badge = '⚡ Speed Champion: ';
                else badge = '';

                const perf = `IQ: ${s.intelligence_score || 0} | TPS: ${s.speed_score || 0}`;
                opt.textContent = `${badge}${s.name} | ${perf} | ${s.size_gb}GB | ${s.price_per_1m}`;
                sotaGroup.appendChild(opt);
            });
        } else {
            const opt = document.createElement('option');
            opt.disabled = true;
            opt.textContent = 'No SOTA models found for this engine';
            sotaGroup.appendChild(opt);
        }
        curator.appendChild(sotaGroup);

        // 3. Suggested Models
        const sugGroup = document.createElement('optgroup');
        sugGroup.label = 'Suggested Models';
        if (data.suggested && data.suggested.length > 0) {
            data.suggested.forEach(s => {
                const opt = document.createElement('option');
                opt.value = JSON.stringify({
                    type: 'cloud',
                    name: s.name,
                    size: s.size_gb,
                    category: s.type
                });
                opt.textContent = `[Suggested] ${s.name} (${s.type === 'speed' ? 'Speed' : 'Intelligence'})`;
                sugGroup.appendChild(opt);
            });
        }
        curator.appendChild(sugGroup);

        // 4. Hierarchy of Defaults
        let defaultVal = '';
        const speedRec = data.suggested?.find(s => s.type === 'speed');
        const residentModels = data.resident || [];

        if (speedRec && residentModels.some(m => m.name.includes(speedRec.name.split(' ')[0]))) {
            const match = residentModels.find(m => m.name.includes(speedRec.name.split(' ')[0]));
            defaultVal = JSON.stringify({ type: 'resident', model: match.name });
        } else if (residentModels.length > 0) {
            defaultVal = JSON.stringify({ type: 'resident', model: residentModels[0].name });
        } else if (speedRec) {
            defaultVal = JSON.stringify({
                type: 'cloud',
                name: speedRec.name,
                size: speedRec.size_gb,
                category: speedRec.type
            });
        }

        if (defaultVal) {
            curator.value = defaultVal;
            handleModelSelection();
        }
        validateStep4();

    } catch (e) {
        addLog(`Curator error: ${e.message}`);
        curator.innerHTML = '<option value="">Error loading models</option>';
    } finally {
        if (loader) loader.classList.add('hidden');
    }
}

async function handleModelSelection() {
    const curator = document.getElementById('model-curator');
    const warning = document.getElementById('vram-warning');
    if (!curator.value) return;

    const selection = JSON.parse(curator.value);
    warning.classList.add('hidden');

    if (selection.type === 'cloud' && selection.size) {
        try {
            const res = await fetch(`${API_URL}/system-info`);
            const specs = await res.json();
            if (selection.size > specs.unified_memory_gb * 0.8) {
                warning.classList.remove('hidden');
            }
        } catch (e) {
            console.error('VRAM check failed', e);
        }
    }
}

function validateStep4() {
    const curator = document.getElementById('model-curator');
    const dbUrl = document.getElementById('db-url').value;
    const nextBtn = document.getElementById('step4-next-btn');

    if (curator.value && dbUrl) {
        nextBtn.disabled = false;
        nextBtn.className = 'w-full py-3 vrt-glacier text-white rounded-xl font-bold hover:opacity-90 transition-opacity scale-105 transition-transform';
    } else {
        nextBtn.disabled = true;
        nextBtn.className = 'w-full py-3 bg-gray-400 text-white rounded-xl font-bold cursor-not-allowed transition-all';
    }
}

function updateActivationState() {
    const curator = document.getElementById('model-curator');
    const activateBtn = document.getElementById('activate-btn');
    const warning = document.getElementById('activation-warning');

    if (!curator.value) {
        activateBtn.classList.add('hidden');
        warning.classList.remove('hidden');
        return;
    }

    const selection = JSON.parse(curator.value);
    if (selection.type === 'resident') {
        activateBtn.classList.remove('hidden');
        warning.classList.add('hidden');
    } else {
        activateBtn.classList.add('hidden');
        warning.classList.remove('hidden');
    }
}

async function downloadSelectedModel() {
    const curator = document.getElementById('model-curator');
    if (!curator.value) return addLog('Please select a model first.');

    const selection = JSON.parse(curator.value);
    if (selection.type === 'resident') return addLog('Model is already resident.');

    addLog(`Acquiring ${selection.name || 'selected model'}...`);
    try {
        const response = await fetch(`${API_URL}/setup/download-model`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                repo_id: selection.repo || selection.name,
                filename: selection.file || 'latest'
            })
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog(`Model acquired: ${data.message}`);
            await populateModelCurator(); // Refresh list
        } else {
            addLog(`Acquisition failed: ${data.message}`);
        }
    } catch (e) {
        addLog(`Download error: ${e.message}`);
    }
}

async function openPathfinder() {
    const path = prompt('Enter the absolute path to your .gguf model file:');
    if (!path) return;

    addLog(`Linking local path: ${path}...`);
    try {
        const response = await fetch(`${API_URL}/setup/link-path`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: path })
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog(`Path linked: ${data.message}`);
            await populateModelCurator(); // Refresh list
        } else {
            addLog(`Link failed: ${data.message}`);
        }
    } catch (e) {
        addLog(`Pathfinder error: ${e.message}`);
    }
}

async function saveDbConfig() {
    const dbType = document.getElementById('db-type').value;
    const dbUrl = document.getElementById('db-url').value;
    addLog(`Saving DB config: ${dbType}...`);
    try {
        const response = await fetch(`${API_URL}/setup/db-config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ db_url: dbUrl })
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog(`Database configured: ${data.message}`);
            validateStep4();
        } else {
            addLog(`DB config failed: ${data.message}`);
        }
    } catch (e) {
        addLog(`DB config error: ${e.message}`);
    }
}

async function completeWizard() {
    addLog(`Activating system with ${selectedProvider}...`);
    try {
        const response = await fetch(`${API_URL}/setup/auto-config`, {
            method: 'POST'
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog('System auto-configured successfully.');
        } else {
            addLog(`Config error: ${data.message}`);
        }
    } catch (e) {
        addLog(`Activation error: ${e.message}`);
    }
    closeWizard();
    checkHealth();
}

async function initWizard() {
    document.getElementById('setup-wizard').classList.remove('hidden');
    try {
        const response = await fetch(`${API_URL}/system-info`);
        const specs = await response.json();

        document.getElementById('hw-specs').innerHTML = `
            <div>CPU: ${specs.cpu_arch}</div>
            <div>RAM: ${specs.total_ram_gb} GB</div>
            <div>Unified Memory: ${specs.unified_memory_gb} GB</div>
            <div>OS: ${specs.os_version}</div>
        `;
        // Enable Step 1 Next Button
        const s1Next = document.getElementById('step1-next-btn');
        if (s1Next) {
            s1Next.disabled = false;
            s1Next.className = 'w-full py-3 vrt-glacier text-white rounded-xl font-bold hover:opacity-90 transition-opacity';
        }
        document.getElementById('final-hw').textContent = specs.cpu_arch;
        document.getElementById('final-mem').textContent = specs.total_ram_gb + ' GB';

        updateVramBar(specs.unified_memory_gb, 0); // Initial state
        await updateEngineStatusIndicators();
    } catch (e) {
        document.getElementById('hw-specs').textContent = 'Error loading system info.';
    }
}

async function updateEngineStatusIndicators() {
    try {
        const response = await fetch(`${API_URL}/setup/engines`);
        const data = await response.json();
        if (data.engines) {
            const engines = data.engines;

            const llamaEl = document.getElementById('status-llama-server');
            if (llamaEl) {
                const engine = engines['llama_cpp'];
                const state = engine?.state || 'missing';
                llamaEl.textContent = state === 'installed' ? '✅ Installed' : '❌ Missing';
                llamaEl.className = `text-[10px] ${state === 'installed' ? 'text-green-600' : 'text-red-400'}`;
            }

            const ollamaEl = document.getElementById('status-ollama');
            if (ollamaEl) {
                const engine = engines['ollama'];
                const state = engine?.state || 'missing';
                ollamaEl.textContent = state === 'installed' ? '✅ Installed' : '❌ Missing';
                ollamaEl.className = `text-[10px] ${state === 'installed' ? 'text-green-600' : 'text-red-400'}`;
            }
        }
    } catch (e) {
        console.error('Error updating engine indicators:', e);
    }
}

function updateVramBar(total, used) {
    const percent = (used / total) * 100;
    const bar = document.getElementById('vram-bar');
    const text = document.getElementById('vram-text');

    bar.style.width = `${Math.min(percent, 100)}%`;
    text.textContent = `${used.toFixed(1)} / ${total.toFixed(1)} GB`;

    if (percent > 90) bar.className = 'h-full bg-red-500 transition-all duration-500';
    else if (percent > 70) bar.className = 'h-full bg-yellow-500 transition-all duration-500';
    else bar.className = 'h-full bg-green-500 transition-all duration-500';
}

async function updateSystemUsage() {
    try {
        const response = await fetch(`${API_URL}/system-usage`);
        const data = await response.json();
        updateVramBar(data.total_gb, data.used_gb);
    } catch (e) {
        console.error('Error updating system usage:', e);
    }
}

async function updateAgentStatus() {
    try {
        const response = await fetch(`${API_URL}/agents/status`);
        const data = await response.json();
        if (data.status === 'success') {
            const agents = data.agents;
            const list = document.getElementById('agent-list');
            list.innerHTML = '';
            for (const [name, config] of Object.entries(agents)) {
                const li = document.createElement('li');
                li.className = 'flex items-center justify-between p-2 bg-gray-50 rounded';
                const port = config.url ? config.url.split(':').pop() : 'N/A';
                li.innerHTML = `
                    <div>
                        <span class="font-medium text-sm">${name}</span>
                        <div class="text-[10px] text-gray-500">${config.model || 'Unknown'} | Port: ${port}</div>
                    </div>
                    <span class="text-xs font-medium px-2 py-1 bg-green-100 text-green-700 rounded-full">Active</span>
                `;
                list.appendChild(li);
            }
        }
    } catch (e) {
        console.error('Error updating agent status:', e);
    }
}

async function updateSessionHistory() {
    try {
        const response = await fetch(`${API_URL}/sessions/history?user_uid=pm_user_001`);
        const data = await response.json();
        const historyContainer = document.getElementById('session-history');
        historyContainer.innerHTML = '';

        const history = data.history || [];
        if (history.length === 0) {
            historyContainer.innerHTML = '<p class="text-xs text-gray-400 italic">No history found.</p>';
            return;
        }

        // Group messages by session or just show last few interactions
        // For now, show the last 10 messages as a simple list
        history.slice(-10).forEach(msg => {
            const div = document.createElement('div');
            div.className = 'p-2 text-[10px] bg-gray-50 border border-gray-100 rounded cursor-pointer hover:bg-gray-100 transition-colors';
            const role = msg.role === 'user' ? '👤' : '🤖';
            div.innerHTML = `<span class="font-bold">${role}</span> ${msg.content.substring(0, 30)}...`;
            historyContainer.appendChild(div);
        });
    } catch (e) {
        console.error('Error updating session history:', e);
        document.getElementById('session-history').innerHTML = '<p class="text-xs text-red-500">Failed to load history.</p>';
    }
}

function addLog(message) {
    const div = document.getElementById('logs');
    const entry = document.createElement('div');
    entry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    logContainer.appendChild(entry);
    logContainer.scrollTop = logContainer.scrollHeight;
}

async function updateAdminOverride(isEnabled) {
    try {
        const response = await fetch(`${API_URL}/toggle-admin`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled: isEnabled })
        });
        const data = await response.json();
        if (data.status === 'success') {
            addLog(`Admin Override: ${isEnabled ? 'ENABLED' : 'DISABLED'}`);
        } else {
            addLog(`Error: ${data.message}`);
        }
    } catch (error) {
        addLog(`Connection Error: ${error.message}`);
    }
}

document.getElementById('admin-override-toggle').addEventListener('change', async (e) => {
    addLog(`Toggling Admin Override...`);
    await updateAdminOverride(e.target.checked);
});

document.getElementById('privacy-mode-toggle').addEventListener('change', (e) => {
    const historyEl = document.getElementById('session-history');
    if (e.target.checked) {
        historyEl.classList.add('privacy-blur');
        addLog('Privacy Mode: Enabled (History Blurred)');
    } else {
        historyEl.classList.remove('privacy-blur');
        addLog('Privacy Mode: Disabled');
    }
});

async function checkHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        const data = await response.json();
        const statusEl = document.getElementById('system-status');
        const healthEl = document.getElementById('health-indicator');

        if (data.status === 'Glacier_Mint_Healthy') {
            statusEl.textContent = 'Healthy';
            statusEl.className = 'font-semibold text-green-600';
            healthEl.textContent = 'LLM: ONLINE';
            healthEl.className = 'px-3 py-1 rounded-full text-xs font-bold bg-green-100 text-green-700';
        } else if (data.status === 'System_Degraded') {
            statusEl.textContent = 'Degraded';
            statusEl.className = 'font-semibold text-yellow-600';
            healthEl.textContent = 'LLM: DEGRADED';
            healthEl.className = 'px-3 py-1 rounded-full text-xs font-bold bg-yellow-100 text-yellow-700';
        } else {
            statusEl.textContent = 'Offline';
            statusEl.className = 'font-semibold text-red-600';
            healthEl.textContent = 'LLM: OFFLINE';
            healthEl.className = 'px-3 py-1 rounded-full text-xs font-bold bg-red-100 text-red-700';
        }
    } catch (e) {
        document.getElementById('system-status').textContent = 'Offline';
    }
}

async function sendMessage() {
    const input = document.getElementById('chat-input');
    const chatWindow = document.getElementById('chat-window');
    const text = input.value.trim();
    if (!text) return;

    // Append User Message
    const userDiv = document.createElement('div');
    userDiv.className = 'flex justify-end';
    userDiv.innerHTML = `<div class="bg-blue-100 text-blue-800 p-2 rounded-lg max-w-[80%] text-sm">${text}</div>`;
    chatWindow.appendChild(userDiv);
    input.value = '';

    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_uid: 'pm_user_001',
                text: text,
                session_id: 'global'
            })
        });
        const data = await response.json();
        const responseText = data.response;

        // Append Agent Message
        const agentDiv = document.createElement('div');
        agentDiv.className = 'flex justify-start';

        let contentHtml = `<div class="bg-white border border-gray-200 p-2 rounded-lg max-w-[80%] text-sm shadow-sm">`;

        if (responseText.includes('REDACTED BY VRT_SAFETY')) {
            contentHtml += `<span class="vrt-ember-text font-bold mr-1">⚠️</span>`;
            contentHtml += `<span class="text-red-600 font-medium">${responseText}</span>`;
        } else {
            contentHtml += `<span>${responseText}</span>`;
        }

        contentHtml += `</div>`;
        agentDiv.innerHTML = contentHtml;
        chatWindow.appendChild(agentDiv);
        chatWindow.scrollTop = chatWindow.scrollHeight;
        updateSessionHistory();

    } catch (error) {
        const errDiv = document.createElement('div');
        errDiv.className = 'text-center text-xs text-red-500 my-2';
        errDiv.textContent = 'Error connecting to VRT_ Core';
        chatWindow.appendChild(errDiv);
    }
}

document.getElementById('send-btn').addEventListener('click', sendMessage);
document.getElementById('chat-input').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

window.onload = async () => {
    addLog('Sling connected to VRT_ Core API...');
    checkHealth();

    try {
        const response = await fetch(`${API_URL}/setup-status`);
        const data = await response.json();
        if (data.setup_required) {
            addLog('First boot detected. Launching Setup Wizard...');
            initWizard();
        } else {
            addLog('System already configured.');
        }
    } catch (e) {
        addLog(`Setup check failed: ${e.message}`);
    }

    updateSystemUsage();
    updateAgentStatus();
    setInterval(checkHealth, 15000);
    setInterval(updateSystemUsage, 10000);
    setInterval(updateAgentStatus, 10000);
    updateSessionHistory();
};