/* Editor regression test without Playwright: drives Edge over the CDP protocol.
   Run: node test-editor.cjs
   It mocks /prompt, /history, /queue and /mobile/vlm-trace, so no GPU work happens.
   Uploads and /view use the real ComfyUI server. Sync repo -> runtime first. */
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const { spawn } = require("node:child_process");

const ROOT = __dirname;
const EDGE = process.env.EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const BASE = process.env.BASE_URL || "http://127.0.0.1:8188";
const FIXTURE = path.resolve(ROOT, "test-fixtures/ui-fixture.png");
const PORT = Number(process.env.CDP_PORT || 9335);
const SHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(ROOT, "test-output");
fs.mkdirSync(SHOT_DIR, { recursive: true });
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

let ws;
let id = 0;
const waiting = new Map();
const events = [];

function send(method, params = {}) {
    const message = { id: ++id, method, params };
    ws.send(JSON.stringify(message));
    return new Promise((resolve, reject) => waiting.set(message.id, { resolve, reject }));
}

async function evaluate(expression) {
    const result = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true, userGesture: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result.result?.value;
}

function assert(value, message) {
    if (!value) throw new Error(message);
}

async function uploadFixture() {
    const bytes = fs.readFileSync(FIXTURE);
    const form = new FormData();
    form.append("image", new Blob([bytes], { type: "image/png" }), "ui-fixture.png");
    form.append("type", "input");
    const response = await fetch(`${BASE}/upload/image`, { method: "POST", body: form });
    if (!response.ok) throw new Error(`upload failed: ${response.status}`);
    const data = await response.json();
    return data.subfolder ? `${data.subfolder}/${data.name}` : data.name;
}

function resetAuthConfig() {
    const candidates = [
        path.join(__dirname, "data", "auth-config.json"),
        path.resolve(__dirname, "..", "..", "ComfyUI_windows_portable", "ComfyUI",
            "custom_nodes", "local_mobile_editor", "data", "auth-config.json"),
        path.resolve(__dirname, "..", "..", "ComfyUI", "custom_nodes", "local_mobile_editor", "data", "auth-config.json"),
    ];
    for (const file of candidates) {
        try { fs.rmSync(file, { force: true }); } catch { }
    }
}

const TRACE_ROLES = JSON.stringify([
    { role: "analyst", status: "done", ms: 2100, input: "User edit request:\nCombine the originals", output: "{}",
        reasoning: "The sofa is the clearest target.",
        parsed: { style: "realistic", scene: "A living room with an orange sofa.", target: "The orange sofa, centre-left.",
            attributes: ["orange fabric", "three cushions"], preserve: ["window", "floor"], ambiguities: [], risk: "Changing the walls as well." } },
    { role: "planner", status: "done", ms: 2600, input: "User edit request:\nCombine the originals\n\nAnalyst notes: {...}", output: "{}",
        reasoning: "Keep the change on the sofa fabric.",
        parsed: { style: "realistic", intent: "Recolor the sofa without touching the room.", visual_prompt: "Internal description",
            editing_plan: "Draft plan: recolor the sofa to teal.", preserve: ["window"], avoid: ["logos"] } },
    { role: "critic", status: "done", ms: 3100, input: "Draft plan: recolor the sofa to teal.", output: "{}",
        reasoning: "The draft missed the floor, which shares the sofa colour.",
        parsed: { style: "realistic", intent: "Recolor the sofa without touching the room.", visual_prompt: "Internal description",
            editing_plan: "Final plan: recolor only the sofa fabric to teal.", preserve: ["window", "floor"], avoid: ["logos", "text"] } },
]);

function mockSource(fixture) {
    return [
        "(() => {",
        `  const roles = ${TRACE_ROLES};`,
        "  const trace = {",
        '    available: true, status: "done", model: "qwen2.5vl:3b", thinking: true, duration_ms: 8200,',
        '    style: "realistic", lineart: false, translated: true, preset: "balanced",',
        '    source_prompt: "Combine the originals", prompt_used: "Combine the originals",',
        '    request: "Combine the originals",',
        '    final_prompt: "Edit <image1>: Combine the originals\\n\\nApply: Final plan: recolor only the sofa fabric to teal.\\n\\nPreserve exactly: window; floor.",',
        "    roles",
        "  };",
        `  const fixture = ${JSON.stringify(fixture)};`,
        "  window.__trace = trace;",
        "  window.__submissions = [];",
        "  const held = JSON.parse(sessionStorage.getItem('__lcimHeld') || '{}');",
        "  const saveHeld = () => sessionStorage.setItem('__lcimHeld', JSON.stringify(held));",
        "  window.__held = held;",
        "  window.__setHeld = (key, state) => { held[key] = state; saveHeld(); };",
        "  window.__releaseAll = () => { Object.keys(held).forEach(key => { if (held[key] === 'hold') held[key] = 'done'; }); saveHeld(); };",
        "  window.__holdNew = false;",
        "  window.__lostNext = false;",
        "  window.__lastPromptId = '';",
        "  window.__workflowRequests = 0;",
        "  const original = window.fetch.bind(window);",
        '  const json = value => new Response(JSON.stringify(value), { status: 200, headers: { "Content-Type": "application/json" } });',
        "  window.fetch = async (input, init) => {",
        '    const url = typeof input === "string" ? input : input.url;',
        '    if (url.includes("/mobile/auth/status") && sessionStorage.getItem("__lcimForceGate") === "1") {',
        '      const session = sessionStorage.getItem("lcim-auth-session-v1") || "";',
        '      return json({ enabled: true, required: !session, local: false, authenticated: Boolean(session), token_enabled: false, password_enabled: true, password_count: 1, auth_env_locked: false, source: "file" }); }',
        '    if (url.includes("/mobile/config")) return json({ vlm_enabled: true, vlm_thinking: true, translate: true, presets: ["balanced","anatomy","lighting","strict","clean"], base_model: true, controlnet: [], lineart: true, vlm_timeout: 45, forecast: true, mask: true });',
        '    if (url.includes("/mobile/vlm-forecast")) {',
        '      window.__forecastRequests = (window.__forecastRequests || 0) + 1;',
        '      if (window.__holdForecast) await new Promise(resolve => init.signal.addEventListener("abort", resolve, { once: true }));',
        '      return json({ available: true, prediction: "The sofa fabric turns teal while the room stays unchanged.", changes: ["Sofa turns teal"], risks: ["A little colour may spill onto the floor"], confidence: 0.78, duration_ms: 900 }); }',
        '    if (url.includes("/mobile/workflow.json")) { window.__workflowRequests++; return original(input, init); }',
        '    if (url.includes("/mobile/vlm-analyze")) return json({ available: true, analysis_id: "analysis-1", plan: roles[2].parsed, trace, final_prompt: trace.final_prompt, denoise: 0.72, prompt_used: trace.prompt_used, translated: true, source_prompt: trace.source_prompt });',
        '    if (url.includes("/mobile/vlm-autotune")) return json({ available: true, denoise: 0.6, resolution: 768, speed: "balanced", structure: true, subject: true, preset: "balanced", rationale: "Small recolour.", confidence: 0.7, duration_ms: 500 });',
        '    if (url.includes("/mobile/vlm-review")) return json({ available: true, verdict: "pass", score: 96, summary: "No obvious new defects.", roles: [], model: "qwen2.5vl:3b", duration_ms: 500 });',
        '    if (url.includes("/mobile/report")) return json({ report: { id: "report-1" } });',
        '    if (url.includes("/mobile/batch-control")) { const body = JSON.parse(init.body); (window.__batchControls = window.__batchControls || []).push(body); return json({ interrupted: true, dequeued: false, wiped: true, vlm_aborted: 0, temp_removed: { removed: 0 }, remaining: 0 }); }',
        '    if (url.includes("/mobile/batch-album")) { const body = JSON.parse(init.body); return json({ token: "album-test", count: body.items.length }); }',
        '    if (url.includes("/mobile/storage/stats")) return json({ ok: true, busy: false, total_bytes: 7340032, total: "7.0 MB", total_files: 40, items: [',
        '      { key: "temp_inputs", label: "Temp", files: 3, bytes: 1048576, size: "1.0 MB" },',
        '      { key: "outputs", label: "Outputs", files: 5, bytes: 3145728, size: "3.0 MB" },',
        '      { key: "journal", label: "Journal", files: 1, bytes: 524288, size: "512.0 KB" },',
        '      { key: "reports_logs", label: "Reports", files: 2, bytes: 262144, size: "256.0 KB" },',
        '      { key: "library_refs", label: "Refs", files: 2, bytes: 2097152, size: "2.0 MB" },',
        '      { key: "caches", label: "Caches", files: 3, bytes: 262144, size: "256.0 KB" } ] });',
        '    if (url.includes("/mobile/storage/purge")) { const body = JSON.parse(init.body); (window.__purges = window.__purges || []).push(body); return json({ ok: true, freed_bytes: 1048576, freed: "1.0 MB", deleted_files: 4, details: {} }); }',
        '    if (url.includes("/mobile/vlm-trace")) return json(Object.assign({}, trace, { prompt_id: new URL(url, location.href).searchParams.get("prompt_id") || "x" }));',
        '    if (url.includes("/upload/image")) return original(input, init);',
        '    if (url.includes("/prompt")) { const body = JSON.parse(init.body); window.__submissions.push(body); window.__lastPromptId = body.prompt_id;',
        '      const lost = window.__lostNext; window.__lostNext = false;',
        '      const state = lost ? "lost" : window.__holdNew ? "hold" : "done"; held[body.prompt_id] = state; saveHeld();',
        '      return json({ prompt_id: body.prompt_id }); }',
        '    if (url.includes("/history/")) { const promptId = decodeURIComponent(url.split("/history/")[1].split("?")[0]);',
        '      if (held[promptId] === "hold" || held[promptId] === "lost") return json({});',
        '      return json({ [promptId]: { status: { status_str: "success" }, outputs: { "13": { images: [{ filename: fixture, type: "input" }] } } } }); }',
        '    if (url.includes("/queue")) { const running = Object.entries(held).filter(([, state]) => state === "hold").map(([key]) => [0, key]); return json({ queue_running: running, queue_pending: [] }); }',
        "    return original(input, init);",
        "  };",
        "})();",
    ].join("\n");
}

async function connect() {
    const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
    const page = list.find(target => target.type === "page");
    if (!page) throw new Error("no page target");
    ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
    ws.onmessage = event => {
        const message = JSON.parse(event.data);
        if (message.id && waiting.has(message.id)) {
            const entry = waiting.get(message.id);
            waiting.delete(message.id);
            if (message.error) entry.reject(new Error(`${message.error.message} ${message.error.data || ""}`));
            else entry.resolve(message.result);
            return;
        }
        if (message.method) events.push(message);
    };
}

async function click(selector) {
    await evaluate(`(() => { const node = document.querySelector(${JSON.stringify(selector)}); if (!node) throw new Error(${JSON.stringify(`missing ${selector}`)}); node.click(); })()`);
}

async function clickText(selector, needle) {
    await evaluate(`(() => {
        const node = [...document.querySelectorAll(${JSON.stringify(selector)})].find(item => item.textContent.trim() === ${JSON.stringify(needle)});
        if (!node) throw new Error("missing " + ${JSON.stringify(needle)});
        node.click();
    })()`);
}

async function setValue(selector, value) {
    await evaluate(`(() => {
        const node = document.querySelector(${JSON.stringify(selector)});
        if (!node) throw new Error(${JSON.stringify(`missing ${selector}`)});
        node.value = ${JSON.stringify(value)};
        node.dispatchEvent(new Event("input", { bubbles: true }));
        node.dispatchEvent(new Event("change", { bubbles: true }));
    })()`);
}

async function setChecked(selector, checked) {
    await evaluate(`(() => { const node = document.querySelector(${JSON.stringify(selector)}); if (node.checked !== ${checked}) node.click(); })()`);
}

async function setFiles(selector, files) {
    const list = Array.isArray(files) ? files : [files];
    const { root } = await send("DOM.getDocument", { depth: -1 });
    const { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector });
    if (!nodeId) throw new Error(`no file input ${selector}`);
    await send("DOM.setFileInputFiles", { nodeId, files: list });
}

async function waitFor(expression, timeout = 10000, label = expression) {
    const deadline = Date.now() + timeout;
    while (Date.now() < deadline) {
        if (await evaluate(expression)) return;
        await sleep(120);
    }
    throw new Error(`timeout: ${label}`);
}

async function text(selector) {
    return evaluate(`document.querySelector(${JSON.stringify(selector)})?.textContent || ""`);
}

async function count(selector) {
    return evaluate(`document.querySelectorAll(${JSON.stringify(selector)}).length`);
}

async function openSettingsDialog() {
    for (let attempt = 0; attempt < 20; attempt++) {
        await click("#settings-open");
        try {
            await waitFor("document.querySelector('#settings-dialog').open", 900);
            return;
        } catch { await sleep(150); }
    }
    const diag = await evaluate(`({
        open: [...document.querySelectorAll('dialog[open]')].map(node => node.id),
        hidden: document.querySelector('#settings-dialog')?.hidden,
        button: Boolean(document.querySelector('#settings-open')),
    })`);
    const errs = events.filter(event => event.method === "Runtime.exceptionThrown")
        .map(event => event.params.exceptionDetails.exception?.description || event.params.exceptionDetails.text);
    throw new Error(`settings dialog did not open ${JSON.stringify(diag)} errs=${errs.join(" | ")}`);
}

/* v1.0.5 UI: default-open, Token Lock info sheet, risk warning, password unlock
   and the sessionStorage session that survives a reload. Runs once (1280px). */
async function testSecurityUi() {
    // Default: locks off, so no gate and no header chip.
    assert((await evaluate("document.querySelector('#auth-dialog').open")) === false, "auth dialog should stay closed by default");
    assert((await evaluate("document.querySelector('#auth-chip').hidden")) === true, "auth chip should stay hidden by default");

    // Settings -> Data -> Security: turning on Token Lock shows the info sheet first.
    await openSettingsDialog();
    await click('.settings-nav button[data-panel="data"]');
    await waitFor("document.querySelector('#security-group') && !document.querySelector('#security-group').closest('.settings-panel').hidden");
    await evaluate("window.__oldEditorDocument = true");
    await setChecked("#set-token-lock", true);
    await waitFor("document.querySelector('#token-info-dialog').open", 6000, "token info dialog");
    assert((await text("#token-info-value")).trim().length > 0, "token info dialog did not show the token");
    assert((await text("#token-info-link")).includes("#token="), "token info dialog did not build the unlock link");
    await click("#token-info-enable");
    await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')", 15000, "reload after enabling the token lock");
    await waitFor("!document.querySelector('#auth-chip').hidden", 6000, "auth chip after enabling the token lock");
    assert(/Unlocked/i.test(await text("#auth-chip")), "loopback should read Unlocked after enabling the token lock");

    // Turning it off again must pass through the security risk warning.
    await openSettingsDialog();
    await click('.settings-nav button[data-panel="data"]');
    await waitFor("document.querySelector('#set-token-lock')?.checked === true", 8000, "token lock state reflected in settings");
    await evaluate("window.__oldEditorDocument = true");
    await setChecked("#set-token-lock", false);
    await waitFor("document.querySelector('#confirm-dialog').open", 6000, "security risk warning");
    assert(/risk warning/i.test(await text("#confirm-title")), "risk warning title missing");
    await click("#confirm-ok");
    await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')", 15000, "reload after disabling the token lock");
    assert((await evaluate("document.querySelector('#auth-chip').hidden")) === true, "auth chip should hide once both locks are off");

    // Add a password, then turn on the password lock for the gate test.
    await openSettingsDialog();
    await click('.settings-nav button[data-panel="data"]');
    await click("#password-add");
    await waitFor("document.querySelector('#password-dialog').open", 6000, "password dialog");
    await setValue("#password-name", "phone");
    await setValue("#password-value", "Ab12Cd34");
    await click("#password-save");
    await waitFor("!document.querySelector('#password-dialog').open", 6000, "password saved");
    await waitFor("document.querySelectorAll('#password-list .password-row').length === 1", 6000, "password row");
    await setChecked("#set-password-lock", true);
    await waitFor("/On:/.test(document.querySelector('#password-lock-state').textContent)", 6000, "password lock on");
    await click("#settings-done");
    await waitFor("!document.querySelector('#settings-dialog').open");

    // Pretend this loopback browser is remote: the gate shows only the password block.
    await evaluate("sessionStorage.setItem('__lcimForceGate', '1')");
    await evaluate("window.__oldEditorDocument = true");
    await send("Page.reload");
    await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')", 15000, "reload into the auth gate");
    await waitFor("document.querySelector('#auth-dialog').open", 8000, "password gate");
    assert((await evaluate("document.querySelector('#auth-token-block').hidden")) === true, "token block should be hidden when only the password lock is on");
    assert((await evaluate("document.querySelector('#auth-password-block').hidden")) === false, "password block should be visible");
    await setValue("#auth-password", "Ab12Cd34");
    await evaluate("window.__oldEditorDocument = true");
    await click("#auth-password-save");
    await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')", 15000, "reload after password unlock");
    assert((await evaluate("Boolean(sessionStorage.getItem('lcim-auth-session-v1'))")) === true, "password session was not kept in sessionStorage");
    assert((await evaluate("document.querySelector('#auth-dialog').open")) === false, "gate should close after unlocking");
    assert(/Unlocked/i.test(await text("#auth-chip")), "chip should read Unlocked after a password unlock");

    // Cleanup: back to the default-off state for the rest of the suite.
    await evaluate("sessionStorage.removeItem('__lcimForceGate'); sessionStorage.removeItem('lcim-auth-session-v1'); localStorage.removeItem('lcim-auth-token-v1')");
    resetAuthConfig();
    await evaluate("window.__oldEditorDocument = true");
    await send("Page.reload");
    await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')", 15000, "reload after auth reset");
    assert((await evaluate("document.querySelector('#auth-chip').hidden")) === true, "auth chip should hide after the reset");
}

async function testStorageCleanup() {
    // The storage routes are mocked in mockSource, so this asserts the UI only
    // and never deletes the real output/ or input/ files on the test machine.
    await openSettingsDialog();
    await click('.settings-nav button[data-panel="data"]');
    await waitFor("document.querySelectorAll('#storage-disk-list .storage-item').length === 6", 8000, "six disk storage items");
    assert((await count("#storage-browser-list .storage-item")) === 4, "four browser storage items missing");
    await waitFor("document.querySelector('#storage-total-text').textContent.trim().length > 0", 4000, "storage total label");
    assert((await evaluate("Boolean(document.querySelector('#purge-all-data'))")) === true, "purge-all button missing");
    assert((await evaluate("document.querySelector('#storage-refresh') ? 1 : 0")) === 1, "storage refresh button missing");

    // Delete one item: a single-target purge call goes out and the row stays.
    await evaluate("window.__purges = []");
    await click("#storage-disk-list .storage-item button[data-kind='disk']");
    await waitFor("document.querySelector('#confirm-dialog').open", 4000, "single item delete confirm");
    assert(/vĩnh viễn|permanent/i.test(await text("#confirm-title")), "delete confirm title missing");
    await click("#confirm-ok");
    await waitFor("(window.__purges || []).length === 1 && window.__purges[0].targets.length === 1", 5000, "single-target purge");

    // Clean all: two-step confirmation, then all six disk targets in one call.
    await evaluate("window.__purges = []");
    await click("#purge-all-data");
    await waitFor("document.querySelector('#confirm-dialog').open", 4000, "purge-all step 1");
    await click("#confirm-ok");
    await waitFor("document.querySelector('#confirm-dialog').open", 4000, "purge-all step 2");
    await click("#confirm-ok");
    await waitFor("(window.__purges || []).length === 1 && window.__purges[0].targets.length >= 6", 5000, "purge-all targets");
    // purgeAllData reloads after ~1 s; let it fire so the next viewport is clean.
    await sleep(1300);
}

async function main() {
    const fixture = await uploadFixture();
    const temp = fs.mkdtempSync(path.join(os.tmpdir(), "lcim-editor-"));
    const copy = (name) => {
        const target = path.join(temp, name);
        fs.copyFileSync(FIXTURE, target);
        return target;
    };
    const twoFiles = ["main-0.png", "main-1.png"].map(copy);
    const manyFiles = Array.from({ length: 18 }, (_, index) => copy(`many-${index}.png`));
    const sixFiles = Array.from({ length: 6 }, (_, index) => copy(`seq-${index}.png`));

    const userData = fs.mkdtempSync(path.join(os.tmpdir(), "lcim-cdp-"));
    const edge = spawn(EDGE, [
        "--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${userData}`,
        "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--disable-features=Translate", "--disable-extensions",
        "about:blank",
    ], { stdio: "ignore" });
    try {
        for (let attempt = 0; attempt < 60; attempt++) {
            try { await connect(); break; } catch { await sleep(300); }
        }
        if (!ws) throw new Error("could not connect to Edge");
        await send("Page.enable");
        // A headless target may become hidden after switching to mobile emulation.
        await send("Emulation.setFocusEmulationEnabled", { enabled: true });
        await send("Runtime.enable");
        await send("DOM.enable");
        await send("Log.enable");
        await send("Page.addScriptToEvaluateOnNewDocument", { source: mockSource(fixture) });

        const failed = [];
        for (const viewport of [{ width: 1280, height: 800 }, { width: 393, height: 852 }, { width: 320, height: 700 }]) {
            events.length = 0;
            await send("Emulation.setDeviceMetricsOverride", { width: viewport.width, height: viewport.height, deviceScaleFactor: 2, mobile: viewport.width < 800 });
            await evaluate("window.__oldEditorDocument = true");
            await send("Page.navigate", { url: `${BASE}/mobile?e2e=1` });
            await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')");
            await evaluate("sessionStorage.clear(); localStorage.clear(); window.__oldEditorDocument = true");
            await send("Page.reload");
            await waitFor("!window.__oldEditorDocument && document.readyState === 'complete' && document.querySelector('#editor')");
            assert((await evaluate("document.documentElement.lang")) === "en", "default language is not English");
            if (viewport.width === 1280) await testSecurityUi();

            // Settings: language + theme, persisted across reload.
            await openSettingsDialog();
            assert(await evaluate("Boolean(document.querySelector('#bg-file') && document.querySelector('#set-bg-zoom') && document.querySelector('#bg-reset'))"), "background controls missing");
            await click('[data-language="en"]');
            await click('[data-theme="dark"]');
            assert((await evaluate("document.documentElement.lang")) === "en", "language did not switch");
            assert((await evaluate("document.documentElement.dataset.theme")) === "dark", "theme did not switch");
            await click("#settings-done");
            await waitFor("!document.querySelector('#settings-dialog').open");
            if (process.env.SCREENSHOT_DIR || viewport.width !== 1280) {
                const shot = await send("Page.captureScreenshot", { format: "png" });
                fs.writeFileSync(path.join(SHOT_DIR, `editor-dark-${viewport.width}.png`), Buffer.from(shot.data, "base64"));
            }
            await send("Page.reload");
            await waitFor("document.readyState === 'complete' && document.querySelector('#editor')");
            assert((await evaluate("document.documentElement.lang")) === "en", "language not persisted");
            assert((await evaluate("document.documentElement.dataset.theme")) === "dark", "theme not persisted");
            await click("#settings-open");
            await click('[data-language="vi"]');
            await click('[data-theme="light"]');
            await click("#settings-done");

            await click("#edit-mode");
            await waitFor("document.querySelector('#edit-mode-dialog').open");
            await click('[data-edit-choice="text"]');
            assert((await evaluate("document.querySelector('#edit-mode').textContent")) === "T", "text-to-image badge did not switch");
            assert((await evaluate("getComputedStyle(document.querySelector('#source-section')).display")) === "none", "text-to-image did not hide the source card");
            assert((await evaluate("getComputedStyle(document.querySelector('#t2i-inline')).display")) !== "none", "text-to-image inline panel missing");
            await click("#edit-mode");
            await waitFor("document.querySelector('#edit-mode-dialog').open");
            await click('[data-edit-choice="manual"]');
            assert((await evaluate("document.querySelector('#edit-mode').textContent")) === "M", "manual mode did not return");
            assert((await evaluate("getComputedStyle(document.querySelector('#source-section')).display")) !== "none", "manual mode did not restore the source card");

            assert((await evaluate("document.querySelector('#resolution-number').value")) === "768", "default resolution changed");
            assert((await evaluate("document.querySelector('[data-mode=\"sequence\"]').getAttribute('aria-pressed')")) === "true", "sequence not default");
            await click("#advanced-options summary");
            assert((await evaluate("document.querySelector('#resolution-settings').hidden")) === true, "resolution panel should start hidden");
            await click("#resolution-toggle");
            assert((await evaluate("document.querySelector('#resolution-settings').hidden")) === false, "resolution toggle failed");

            await click('[data-mode="combine"]');
            await setFiles("#source-file", twoFiles);
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 2");
            await waitFor("document.querySelector('#mask-image').complete");
            await setValue("#prompt", "Combine the originals");
            try {
                await waitFor("document.querySelector('#forecast-card').dataset.state === 'done'", 10000, "forecast card");
            } catch (error) {
                const diagnostic = await evaluate(`({ visibility: document.visibilityState,
                    state: document.querySelector('#forecast-card').dataset.state,
                    hidden: document.querySelector('#forecast-card').hidden,
                    summary: document.querySelector('#forecast-summary').textContent })`);
                throw new Error(`${error.message}: ${JSON.stringify(diagnostic)}`);
            }
            assert(/teal/.test(await text("#forecast-summary")), "forecast summary missing");
            if (viewport.width === 1280) {
                await evaluate("window.__holdForecast = true");
                await click("#forecast-refresh");
                await waitFor("window.__forecastRequests === 2", 10000, "forecast request to cancel");
                await click("#settings-open");
                await setChecked("#set-forecast", false);
                await waitFor("document.querySelector('#forecast-card').hidden");
                await evaluate("window.__holdForecast = false");
                await setChecked("#set-forecast", true);
                await click("#settings-done");
                await waitFor("window.__forecastRequests === 3 && document.querySelector('#forecast-card').dataset.state === 'done'", 10000, "forecast resumes with same input");
                await setValue("#prompt", "Combine the originals with a brighter room");
                assert((await evaluate("document.querySelector('#forecast-card').dataset.state")) === "stale", "forecast did not invalidate");
                assert(!/teal/.test(await text("#forecast-summary")), "stale forecast still visible");
                await setValue("#prompt", "Combine the originals");
            }
            await setValue("#negative-prompt", "blur");
            await setValue("#resolution-slider", "832");
            assert((await evaluate("document.querySelector('#resolution-number').value")) === "832", "slider did not update number");
            await setValue("#resolution-number", "704");
            assert((await evaluate("document.querySelector('#resolution-slider').value")) === "704", "number did not update slider");

            // Mask / protect / outpaint controls.
            await click("#tools-open");
            await waitFor("document.querySelector('#tools-dialog').open");
            await click('#tools-dialog [data-mask-tool="brush"]');
            const painted = await evaluate(`(async () => {
                const canvas = document.querySelector('#mask-canvas');
                const rect = canvas.getBoundingClientRect();
                const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
                const make = (type, x, y) => new PointerEvent(type, { bubbles: true, pointerId: 7, pointerType: 'touch', clientX: x, clientY: y, button: 0 });
                canvas.dispatchEvent(make('pointerdown', rect.left + rect.width * .3, rect.top + rect.height * .3));
                await wait(120);
                canvas.dispatchEvent(make('pointermove', rect.left + rect.width * .6, rect.top + rect.height * .6));
                await wait(120);
                canvas.dispatchEvent(make('pointerup', rect.left + rect.width * .6, rect.top + rect.height * .6));
                await wait(120);
                return document.querySelector('#mask-summary').textContent;
            })()`);
            assert(painted.length > 0, "mask summary is empty");
            await setChecked("#mask-protect", true);
            assert(/Bảo vệ/.test(await text("#mask-summary")), "protect mode not shown");
            await setChecked("#outpaint-enable", true);
            assert(/Mở rộng/.test(await text("#mask-summary")), "outpaint summary missing");
            assert((await evaluate("document.querySelector('#outpaint-hint').hidden")) === false, "outpaint hint hidden");
            await setValue("#outpaint-ratio", "16:9");
            await setChecked("#outpaint-enable", false);
            await setChecked("#mask-protect", false);
            await click("#mask-clear");
            assert((await text("#mask-summary")).trim() === "", "mask did not clear");

            await click("#add-group");
            await waitFor("document.querySelectorAll('#extra-groups .extra-group').length === 1");
            await setFiles(".group-file input", [copy("reference.png")]);
            await waitFor("document.querySelectorAll('#extra-groups .image-item').length === 1");
            await click(".group-prompts summary");
            await evaluate(`(() => {
                const areas = document.querySelectorAll('.group-prompts textarea');
                areas[0].value = 'Use the reference colors';
                areas[0].dispatchEvent(new Event('input', { bubbles: true }));
                areas[1].value = 'No logos';
                areas[1].dispatchEvent(new Event('input', { bubbles: true }));
            })()`);

            // Rename the first tab, then add a second tab and switch back.
            await evaluate("document.querySelector('.tab-select').dispatchEvent(new MouseEvent('dblclick', { bubbles: true }))");
            await waitFor("document.querySelector('#rename-dialog').open");
            await setValue("#rename-input", "Ghep anh");
            await evaluate("document.querySelector('#rename-dialog form').requestSubmit(document.querySelector('#rename-save'))");
            await waitFor("document.querySelector('.tab-select .tab-label').textContent === 'Ghep anh'");

            await click("#add-tab");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 0");
            await clickText(".tab-select", "Ghep anh");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 2");
            assert((await evaluate("document.querySelector('.group-prompts textarea:last-of-type')?.value || [...document.querySelectorAll('.group-prompts textarea')].at(-1).value")) === "No logos", "group prompt lost after tab switch");

            // Run combine with an uploaded reference group.
            const beforeCount = await evaluate("window.__submissions.length");
            await click("#run");
            await waitFor("!document.querySelector('#result-view').hidden", 15000, "combine result");
            const graph = await evaluate(`window.__submissions[window.__submissions.length - 1].prompt`);
            const combined = await evaluate(`(() => {
                const item = window.__submissions[window.__submissions.length - 1];
                return { graph: item.prompt, extra: item.extra_data };
            })()`);
            assert(combined.graph["5"].inputs["images.image_2"][0] === "15", "second image not on node 15");
            assert(combined.graph["5"].inputs["images.image_3"][0] === "16", "group image not on node 16");
            assert(combined.graph["5"].inputs.resolution === (combined.graph["21"] ? 0 : 704), `resolution not applied: ${combined.graph["5"].inputs.resolution}; prepared=${Boolean(combined.graph["21"])}; tab=${JSON.stringify(await evaluate("(() => { const d = JSON.parse(sessionStorage.getItem('qwen-editor-workspaces-v2')); const t = d.tabs.find(x => x.id === d.selectedId); return { resolution: t.resolution, outpaint: t.outpaint, maskCount: t.maskCount, denoise: t.denoise }; })()"))}`);
            assert(!combined.graph["21"] || combined.graph["11"].class_type === "KSampler", "prepared image did not use KSampler");
            assert(/Use the reference colors/.test(combined.graph["5"].inputs.prompt), "group positive prompt missing");
            assert(/No logos/.test(combined.graph["5"].inputs.prompt), "group negative prompt missing");
            assert(combined.graph["5"].inputs.negative_prompt === "", "top negative prompt should stay empty");
            assert((await evaluate("window.__submissions.length")) === beforeCount + 1, "combine submitted twice");

            // VLM reasoning dialog.
            await click("#vlm-open");
            await waitFor("document.querySelector('#vlm-dialog').open");
            await waitFor("document.querySelectorAll('#vlm-roles .vlm-role').length === 3", 8000, "vlm roles");
            assert((await text("#vlm-status")) === "3 vai · xong", `vlm status: ${await text("#vlm-status")}`);
            assert(/Edit <image1>/.test(await text("#vlm-final-text")), "final prompt missing");
            const dialogOverflow = await evaluate("document.documentElement.scrollWidth - innerWidth");
            assert(dialogOverflow <= 1, `dialog overflow at ${viewport.width}: ${dialogOverflow}`);
            await click("#vlm-close");

            // Reload restores the workspace and the result.
            await send("Page.reload");
            await waitFor("document.readyState === 'complete' && document.querySelector('#editor')");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 2", 8000, "restored images");
            await waitFor("!document.querySelector('#result-view').hidden", 8000, "restored result");

            if (viewport.width === 1280) {
                // Many images collapse into contact sheets.
                await click("#add-tab");
                await click('[data-mode="combine"]');
                await setFiles("#source-file", manyFiles);
                await waitFor("document.querySelectorAll('#image-list .image-item').length === 18", 15000, "18 images");
                assert((await evaluate("document.querySelector('#capacity-hint').hidden")) === false, "capacity hint missing for 18 images");
                await setValue("#prompt", "Combine all images");
                assert((await evaluate("document.querySelector('#resolution-number').value")) === "768", "new tab resolution drifted");
                await evaluate("window.__holdNew = true");
                await click("#run");
                await waitFor("window.__submissions.length === 1", 15000, "18-image submission");
                const heldLarge = await evaluate("window.__submissions[0].prompt_id");
                const many = await evaluate("window.__submissions[0].prompt");
                await clickText(".tab-select", "Ghep anh");
                assert((await evaluate("!document.querySelector('#result-view').hidden")) === true, "first result lost");
                await evaluate(`(() => { const tabs = [...document.querySelectorAll('.tab-select')]; tabs.at(-1).click(); })()`);
                await waitFor("document.querySelector('.tab-item.selected .tab-close').disabled === true");
                await waitFor("/Đang xử lý trên laptop/.test(document.querySelector('#status').textContent)", 10000, "processing status");
                const sameClient = await evaluate("sessionStorage.getItem('qwen-editor-client-v2')");
                await send("Page.reload");
                await waitFor("document.readyState === 'complete' && document.querySelector('#editor')");
                assert((await evaluate("sessionStorage.getItem('qwen-editor-client-v2')")) === sameClient, "client id changed after reload");
                assert((await evaluate("document.querySelector('#run').disabled")) === true, "run should stay disabled while recovering");
                await evaluate(`window.__setHeld(${JSON.stringify(heldLarge)}, "done")`);
                await waitFor("/Đã xong · ảnh đã lưu trên laptop/.test(document.querySelector('#status').textContent)", 20000, "recovered result");
                const slots = Object.keys(many["5"].inputs).filter(key => key.startsWith("images.image_")).length;
                assert(slots === 1 + Math.ceil(17 / Math.ceil(17 / 15)), `contact-sheet slots wrong: ${slots}`);
                assert(/contact sheet/.test(many["5"].inputs.prompt), "contact sheet prompt missing");
                await waitFor("document.querySelectorAll('#image-list .image-item').length === 18", 8000, "18 images restored");

                // Lost job surfaces an error and re-enables the run button.
                await click("#add-tab");
                await click('[data-mode="combine"]');
                await setFiles("#source-file", twoFiles[0]);
                await waitFor("document.querySelectorAll('#image-list .image-item').length === 1");
                await setValue("#prompt", "Lost job test");
                await evaluate("window.__lostNext = true");
                await click("#run");
                await waitFor("/Lượt chạy không còn trên server/.test(document.querySelector('#status').textContent)", 20000, "lost job message");
                assert((await evaluate("document.querySelector('#run').disabled")) === false, "run not re-enabled after loss");
                await evaluate("window.__lostNext = false");

                // Separate edits run in order and survive a reload mid-batch.
                // v1.0.6 dispatch keeps the whole 16-image window in flight, so
                // all six jobs start at once instead of the old five-job cap.
                await click("#add-tab");
                await setFiles("#source-file", sixFiles);
                await waitFor("document.querySelectorAll('#image-list .image-item').length === 6");
                await setValue("#prompt", "Apply the same edit independently");
                // v1.0.7 default window is 2; this test wants all six in flight.
                await setValue("#batch-window", "16");
                await evaluate("window.__holdNew = true");
                const sequenceBase = await evaluate("window.__submissions.length");
                await click("#run");
                try {
                    await waitFor(`window.__submissions.length === ${sequenceBase + 6}`, 20000, "six sequence jobs");
                } catch (error) {
                    const state = await evaluate(`(() => {
                        const data = JSON.parse(sessionStorage.getItem('qwen-editor-workspaces-v2'));
                        const tab = data.tabs.find(item => item.id === data.selectedId);
                        return { submissions: window.__submissions.length, status: document.querySelector('#status').textContent,
                            busy: tab.busy, mode: tab.mode, images: tab.images.length, windowStart: tab.windowStart,
                            total: tab.totalRounds, jobs: tab.sequenceJobs?.length, states: tab.states, prompt: tab.prompt, runDisabled: document.querySelector('#run').disabled,
                            held: window.__held };
                    })()`);
                    throw new Error(`${error.message}\n${JSON.stringify(state)}`);
                }
                const firstJob = await evaluate(`window.__submissions[${sequenceBase}].prompt_id`);
                const firstGraphs = await evaluate(`window.__submissions.slice(${sequenceBase}, ${sequenceBase + 6}).map(item => item.prompt)`);
                assert((await evaluate("document.querySelector('#prompt').disabled")) === true, "prompt should lock while running");
                assert((await evaluate("document.querySelector('#resolution-number').disabled")) === true, "resolution should lock while running");
                // The album panel shows the batch controls only in sequence mode.
                assert((await evaluate("document.querySelector('#album-panel').hidden")) === false, "album panel missing during a batch");
                assert((await evaluate("document.querySelector('#skip-run').hidden")) === false, "skip button missing during a batch");
                assert((await evaluate("document.querySelector('#hard-stop').hidden")) === false, "hard stop button missing during a batch");
                await send("Page.reload");
                await waitFor("document.readyState === 'complete' && document.querySelector('#editor')");
                assert((await evaluate("document.querySelector('#run').disabled")) === true, "run should stay disabled after reload");
                await evaluate(`window.__setHeld(${JSON.stringify(firstJob)}, "done")`);
                await waitFor("document.querySelectorAll('#result-list .result-item').length === 1", 15000, "first sequence result");
                await evaluate("window.__releaseAll()");
                await waitFor("/Hoàn tất 6 lượt theo thứ tự/.test(document.querySelector('#status').textContent)", 25000, "sequence complete");
                const sequenceGraphs = firstGraphs;
                for (const item of sequenceGraphs) {
                    assert(Object.keys(item["5"].inputs).filter(key => key.startsWith("images.image_")).length === 1, "sequence image slots wrong");
                    assert(/Apply the same edit independently/.test(item["5"].inputs.prompt), "sequence prompt missing");
                    assert(item["5"].inputs.negative_prompt === "", "sequence negative prompt should stay empty");
                }
                const seeds = sequenceGraphs.map(item => item["8"].inputs.noise_seed);
                assert(new Set(seeds).size === 1, "sequence seeds differ");
                assert((await count("#result-list .result-item")) === 6, "sequence results missing");
                const downloadAll = await evaluate(`({
                    hidden: document.querySelector('#download-all').hidden,
                    text: document.querySelector('#download-all').textContent })`);
                assert(!downloadAll.hidden && /6/.test(downloadAll.text), `download-all missing: ${JSON.stringify(downloadAll)}`);
                assert((await evaluate("document.querySelector('#download-all-photos').hidden")) === false, "download-to-photos button missing");
                // v1.0.7: Split toggle sits on the Before/After bar, and the zoom cluster exists.
                const resultBar = await evaluate(`(() => {
                    const bar = document.querySelector('.compare-bar');
                    return { hasSplit: Boolean(bar && bar.querySelector('#split-toggle')),
                        hasZoom: Boolean(document.querySelector('#result-zoom-in') && document.querySelector('#result-zoom-out') && document.querySelector('#result-zoom-reset')),
                        splitOff: document.querySelector('#split-toggle').getAttribute('aria-pressed') };
                })()`);
                assert(resultBar.hasSplit, "split toggle not on the Before/After bar");
                assert(resultBar.hasZoom, "result zoom controls missing");
                assert(resultBar.splitOff === "false", "split should default off");
                // Zoom changes the result transform; reset returns to scale 1.
                await evaluate("document.querySelector('#result-zoom-in').click()");
                const zoomed = await evaluate("document.querySelector('#result-canvas').style.transform");
                assert(/scale\(1\.[0-9]/.test(zoomed), `zoom did not apply: ${zoomed}`);
                await evaluate("document.querySelector('#result-zoom-reset').click()");
                assert(/scale\(1\)/.test(await evaluate("document.querySelector('#result-canvas').style.transform")), "zoom reset failed");
                // Hard stop must render as plain text with no ⏹ icon.
                assert(!/⏹/.test(await text("#hard-stop")), "hard stop still shows an icon");
                // VLM reasoning sheet shows the Analyze-now affordance instead of a blank box.
                await click("#vlm-open");
                await waitFor("document.querySelector('#vlm-dialog').open");
                assert((await evaluate("Boolean(document.querySelector('#vlm-analyze-now'))")) === true, "analyze-vlm-now button missing");
                await evaluate("document.querySelector('#vlm-close').click()");
                // Module library loads built-in modules and a group can be created.
                await click("#library-open");
                await waitFor("document.querySelector('#library-dialog').open");
                await waitFor("document.querySelectorAll('.library-module').length > 0", 8000, "library modules");
                const libraryCount = await evaluate("document.querySelectorAll('.library-module').length");
                assert(libraryCount >= 6, `library modules missing: ${libraryCount}`);
                await evaluate("document.querySelector('.library-module .run, .library-module .action').click()");
                await waitFor("document.querySelector('#active-modules').hidden === false", 5000, "active module chip");
                await click("#library-done");

                // Result selection + language switch localizes stored status.
                await evaluate("document.querySelector('#result-list .result-item').click()");
                const href = await evaluate("document.querySelector('#download').getAttribute('href')");
                assert(href.startsWith("blob:") || decodeURIComponent(href).includes(fixture), `download href: ${href}`);
                assert((await evaluate("document.querySelector('#download').download")).length > 0, "download filename missing");
                await click("#settings-open");
                await click('[data-language="en"]');
                await click("#settings-done");
                assert((await text("#status")) === "Completed 6 separate edits", `localized status: ${await text("#status")}`);
                assert((await text("#result-list .result-item")) === "Image 1", "localized result label");
                await click("#settings-open");
                await click('[data-language="vi"]');
                await click("#settings-done");

                // v1.0.6 Album: more than five images open at once, Skip and Hard stop.
                await click("#add-tab");
                await setFiles("#source-file", sixFiles);
                await waitFor("document.querySelectorAll('#image-list .image-item').length === 6");
                await setValue("#prompt", "Album skip and stop");
                // Window 16 so all six album jobs launch together for Skip/Hard stop.
                await setValue("#batch-window", "16");
                await evaluate("window.__holdNew = true; window.__batchControls = []");
                const albumBase = await evaluate("window.__submissions.length");
                await click("#run");
                await waitFor(`window.__submissions.length === ${albumBase + 6}`, 20000, "six album jobs in one window");
                await waitFor("document.querySelectorAll('#album-grid .album-cell').length === 6", 8000, "album grid cells");
                assert((await evaluate("document.querySelector('#album-panel').hidden")) === false, "album panel hidden during a batch");
                await waitFor("/6\\/16/.test(document.querySelector('#album-progress').textContent)", 8000, "album progress window count");
                assert(/0\/6 xong/.test(await evaluate("document.querySelector('#album-progress').textContent")), `album progress text missing: ${await evaluate("document.querySelector('#album-progress').textContent")}`);
                // Skip the image currently drawing: its job is interrupted, state skipped.
                await click("#skip-run");
                await waitFor("document.querySelectorAll('#album-grid .album-cell.state-skipped').length === 1", 8000, "skipped album cell");
                await waitFor("window.__batchControls.some(c => c.action === 'skip')", 8000, "skip batch-control call");
                // Hard stop needs two taps; finished and skipped images stay.
                await click("#hard-stop");
                assert(/lần nữa/i.test(await text("#hard-stop")), "hard stop did not arm on the first tap");
                await click("#hard-stop");
                await waitFor("window.__batchControls.some(c => c.action === 'hard_stop')", 8000, "hard_stop batch-control call");
                await waitFor("document.querySelectorAll('#album-grid .album-cell.state-stopped').length >= 4", 8000, "stopped album cells");
                assert(/DỪNG|dừng lô/i.test(await text("#status")), `hard stop status missing: ${await text("#status")}`);
                await evaluate("window.__holdNew = false");
                // A missing job inside a sequence shows a per-image error.
                await click("#add-tab");
                await setFiles("#source-file", sixFiles[0]);
                await waitFor("document.querySelectorAll('#image-list .image-item').length === 1");
                await setValue("#prompt", "Missing sequence job");
                await evaluate("window.__lostNext = true");
                await click("#run");
                await waitFor("document.querySelectorAll('#result-list .result-error').length === 1", 20000, "sequence error");
                assert((await evaluate("document.querySelector('#run').disabled")) === false, "run not re-enabled after sequence error");
            }

            // Multi-paste tray: two consecutive paste events fill it, then load as source.
            await click("#add-tab");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 0");
            await click("#source-paste");
            await waitFor("document.querySelector('#multi-paste-dialog').open");
            const traySheet = await evaluate(`(() => {
                const rect = document.querySelector('#multi-paste-dialog .sheet').getBoundingClientRect();
                return { left: rect.left, right: rect.right, width: innerWidth,
                    overflow: document.documentElement.scrollWidth - innerWidth,
                    focused: document.activeElement.id };
            })()`);
            assert(traySheet.overflow <= 1, `multi-paste overflow at ${viewport.width}: ${traySheet.overflow}`);
            assert(traySheet.left >= -1 && traySheet.right <= traySheet.width + 1, `multi-paste sheet off-screen at ${viewport.width}`);
            assert(traySheet.focused === "multi-paste-zone", `multi-paste zone not focused: ${traySheet.focused}`);
            await evaluate(`(async () => {
                const draw = color => new Promise(resolve => {
                    const canvas = document.createElement('canvas');
                    canvas.width = 48; canvas.height = 48;
                    const context = canvas.getContext('2d');
                    context.fillStyle = color; context.fillRect(0, 0, 48, 48);
                    canvas.toBlob(resolve, 'image/png');
                });
                const paste = blobs => {
                    const transfer = new DataTransfer();
                    blobs.forEach((blob, index) => transfer.items.add(new File([blob], 'clip-' + index + '.png', { type: 'image/png' })));
                    const event = new ClipboardEvent('paste', { bubbles: true, cancelable: true });
                    Object.defineProperty(event, 'clipboardData', { value: transfer });
                    document.dispatchEvent(event);
                };
                paste([await draw('#e0492f')]);
                paste([await draw('#2f6fe0')]);
            })()`);
            await waitFor("document.querySelectorAll('#multi-paste-grid .multi-paste-item').length === 2", 8000, "two pasted thumbnails");
            assert((await evaluate("document.querySelector('#multi-paste-dialog').open")) === true, "multi-paste dialog closed after paste");
            assert((await evaluate("document.activeElement.id")) === "multi-paste-zone", "multi-paste focus lost after paste");
            const tabsBeforePaste = await evaluate("document.querySelectorAll('#tabs .tab-item').length");
            await click("#multi-paste-source");
            await waitFor("!document.querySelector('#multi-paste-dialog').open");
            // In sequence mode the tray fills this tab's album instead of
            // spawning one tab per image; both files land as album images.
            await waitFor("document.querySelectorAll('#album-grid .album-cell').length === 2", 8000, "pasted album images");
            const tabsAfterPaste = await evaluate("document.querySelectorAll('#tabs .tab-item').length");
            assert(tabsAfterPaste === tabsBeforePaste, `sequence paste should not add tabs: ${tabsBeforePaste} -> ${tabsAfterPaste}`);
            await click('[data-mode="combine"]');
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 2", 8000, "pasted source images in combine");

            // The same tray adds every image to the current tab's reference group.
            await click("#source-paste");
            await waitFor("document.querySelector('#multi-paste-dialog').open");
            await evaluate(`(async () => {
                const draw = color => new Promise(resolve => {
                    const canvas = document.createElement('canvas');
                    canvas.width = 48; canvas.height = 48;
                    const context = canvas.getContext('2d');
                    context.fillStyle = color; context.fillRect(0, 0, 48, 48);
                    canvas.toBlob(resolve, 'image/png');
                });
                const transfer = new DataTransfer();
                const colors = ['#28a05a', '#d8a22c'];
                for (let index = 0; index < colors.length; index++) {
                    const blob = await draw(colors[index]);
                    transfer.items.add(new File([blob], 'group-' + index + '.png', { type: 'image/png' }));
                }
                const event = new ClipboardEvent('paste', { bubbles: true, cancelable: true });
                Object.defineProperty(event, 'clipboardData', { value: transfer });
                document.dispatchEvent(event);
            })()`);
            await waitFor("document.querySelectorAll('#multi-paste-grid .multi-paste-item').length === 2", 8000, "group pasted thumbnails");
            await click("#multi-paste-group");
            await waitFor("!document.querySelector('#multi-paste-dialog').open");
            await waitFor("document.querySelectorAll('#extra-groups .image-item').length === 2", 8000, "pasted group images");
            assert((await evaluate("document.querySelector('[data-mode=\"combine\"]').getAttribute('aria-pressed')")) === "true", "group paste did not switch to combine");

            // Android IME commitContent: beforeinput carries image files.
            await click("#source-paste");
            await waitFor("document.querySelector('#multi-paste-dialog').open");
            const beforeInput = await evaluate(`(async () => {
                const blob = await new Promise(resolve => {
                    const canvas = document.createElement('canvas');
                    canvas.width = 48; canvas.height = 48;
                    const context = canvas.getContext('2d');
                    context.fillStyle = '#8a4fd2'; context.fillRect(0, 0, 48, 48);
                    canvas.toBlob(resolve, 'image/png');
                });
                const transfer = new DataTransfer();
                transfer.items.add(new File([blob], 'ime-commit.png', { type: 'image/png' }));
                const zone = document.querySelector('#multi-paste-zone');
                const event = new InputEvent('beforeinput', { bubbles: true, cancelable: true, inputType: 'insertFromPaste' });
                Object.defineProperty(event, 'dataTransfer', { value: transfer });
                zone.dispatchEvent(event);
                return { prevented: event.defaultPrevented, open: document.querySelector('#multi-paste-dialog').open };
            })()`);
            assert(beforeInput.prevented && beforeInput.open, `beforeinput image not captured: ${JSON.stringify(beforeInput)}`);
            await waitFor("document.querySelectorAll('#multi-paste-grid .multi-paste-item').length === 1", 8000, "IME beforeinput image");

            // Android keyboard DOM injection: an <img> inside the zone becomes a tray image.
            await evaluate(`(() => {
                const canvas = document.createElement('canvas');
                canvas.width = 48; canvas.height = 48;
                const context = canvas.getContext('2d');
                context.fillStyle = '#2d9c75'; context.fillRect(0, 0, 48, 48);
                const image = document.createElement('img');
                image.src = canvas.toDataURL('image/png');
                const zone = document.querySelector('#multi-paste-zone');
                zone.appendChild(image);
                zone.dispatchEvent(new Event('input', { bubbles: true }));
            })()`);
            await waitFor("document.querySelectorAll('#multi-paste-grid .multi-paste-item').length === 2", 8000, "keyboard injected image");
            const zoneState = await evaluate(`(() => {
                const zone = document.querySelector('#multi-paste-zone');
                return { images: zone.querySelectorAll('img').length, text: zone.textContent.trim() };
            })()`);
            assert(zoneState.images === 0 && zoneState.text === "", `multi-paste zone not cleared: ${JSON.stringify(zoneState)}`);
            await click("#multi-paste-clear");
            await click("#multi-paste-close");
            await waitFor("!document.querySelector('#multi-paste-dialog').open");

            // Switch multi-paste off: the button pastes only the latest image, no tray.
            await click("#add-tab");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 0");
            const toggled = await evaluate(`(() => {
                const setting = document.querySelector('#set-multi-paste');
                setting.checked = false;
                setting.dispatchEvent(new Event('change', { bubbles: true }));
                return { setting: setting.checked, dialog: document.querySelector('#multi-paste-enabled').checked };
            })()`);
            assert(!toggled.setting && !toggled.dialog, `multi-paste toggles did not sync: ${JSON.stringify(toggled)}`);
            const pasteLabel = await evaluate("document.querySelector('#source-paste span[data-en]').textContent");
            assert(/ảnh mới nhất/.test(pasteLabel), `paste label not updated: ${pasteLabel}`);
            await evaluate(`(async () => {
                const blob = await new Promise(resolve => {
                    const canvas = document.createElement('canvas');
                    canvas.width = 40; canvas.height = 40;
                    const context = canvas.getContext('2d');
                    context.fillStyle = '#c96a2f'; context.fillRect(0, 0, 40, 40);
                    canvas.toBlob(resolve, 'image/png');
                });
                let clipboard = navigator.clipboard;
                if (!clipboard) {
                    clipboard = {};
                    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: clipboard });
                }
                Object.defineProperty(clipboard, 'read', {
                    configurable: true,
                    value: async () => [{ types: ['image/png'], getType: async () => blob }],
                });
            })()`);
            await click("#source-paste");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 1", 8000, "latest clipboard image");
            assert((await evaluate("document.querySelector('#multi-paste-dialog').open")) === false, "multi-paste dialog opened while disabled");
            // v1.0.7: Clear all source images resets the row + file input.
            await click("#clear-sources");
            await waitFor("document.querySelectorAll('#image-list .image-item').length === 0", 5000, "clear all sources");
            assert((await evaluate("document.querySelector('#clear-sources').hidden")) === true, "clear-sources should hide with no images");
            await evaluate(`(() => {
                const setting = document.querySelector('#set-multi-paste');
                setting.checked = true;
                setting.dispatchEvent(new Event('change', { bubbles: true }));
            })()`);

            const overflow = await evaluate("document.documentElement.scrollWidth - innerWidth");
            assert(overflow <= 1, `horizontal overflow at ${viewport.width}: ${overflow}`);
            const shot = await send("Page.captureScreenshot", { format: "png" });
            fs.writeFileSync(path.join(SHOT_DIR, `editor-${viewport.width}.png`), Buffer.from(shot.data, "base64"));

            // Storage & permanent cleanup UI (mocked routes; safe to run).
            if (viewport.width === 320) await testStorageCleanup();

            const errors = events.filter(event => event.method === "Runtime.exceptionThrown")
                .map(event => event.params.exceptionDetails.exception?.description || event.params.exceptionDetails.text);
            failed.push(...errors.map(error => `${viewport.width}px: ${error}`));
            console.log(`PASS ${viewport.width}px`);
        }
        assert(failed.length === 0, `page errors: ${failed.join(" | ")}`);
        console.log("PASS editor test");
    } finally {
        resetAuthConfig();
        try { ws?.close(); } catch { }
        edge.kill();
        await sleep(300);
        try { fs.rmSync(userData, { recursive: true, force: true }); } catch { }
        try { fs.rmSync(temp, { recursive: true, force: true }); } catch { }
    }
}

main().catch(error => { console.error("FAIL", error); process.exitCode = 1; });
