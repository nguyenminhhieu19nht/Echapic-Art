/* UI smoke test without Playwright: drives Edge over the CDP protocol.
   Run: node test-ui.cjs
   It mocks /prompt, /history, /queue, /mobile/vlm-analyze and /mobile/vlm-trace,
   so no GPU work happens. Uploads use the real /upload/image route. */
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const { spawn } = require("node:child_process");

const ROOT = __dirname;
const EDGE = process.env.EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const BASE = process.env.BASE_URL || "http://127.0.0.1:8188";
const FIXTURE = path.resolve(ROOT, "test-fixtures/ui-fixture.png");
const OUTPUT = path.resolve(ROOT, "test-output");
fs.mkdirSync(OUTPUT, { recursive: true });
const PORT = 9333;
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

const MOCK = [
    "(() => {",
    "  const trace = {",
    '    available: true, status: "done", model: "qwen2.5vl:3b", thinking: true, duration_ms: 8200,',
    '    style: "realistic", lineart: false, translated: true, preset: "anatomy",',
    '    source_prompt: "Doi mau ao thanh xanh", prompt_used: "Change the shirt colour to blue",',
    '    request: "Doi mau ao thanh xanh",',
    '    final_prompt: "Edit <image1>: Change the shirt colour to blue\\n\\nApply: Final: recolour only the shirt fabric to blue.\\n\\nPreserve exactly: face; logo.",',
    "    denoise: 0.72,",
    "    roles: [",
    '      { role: "analyst", status: "done", ms: 2100, input: "User edit request:\\nChange the shirt colour to blue",',
    '        output: "{}", reasoning: "The shirt is the target.",',
    '        parsed: { style: "realistic", scene: "A person in a studio.", target: "The shirt, centre.",',
    '          attributes: ["blue fabric"], preserve: ["face", "logo"], ambiguities: [], risk: "Changing the face." } },',
    '      { role: "planner", status: "done", ms: 2600, input: "User edit request:\\nChange the shirt colour to blue\\n\\nAnalyst notes: {...}",',
    '        output: "{}", reasoning: "Keep the logo.",',
    '        parsed: { style: "realistic", intent: "Recolour the shirt.", visual_prompt: "Internal description",',
    '          editing_plan: "Draft: recolour the shirt blue.", preserve: ["face"], avoid: ["logos"], denoise: 0.7 } },',
    '      { role: "critic", status: "done", ms: 3100, input: "Draft: recolour the shirt blue.", output: "{}",',
    '        reasoning: "The logo must stay.",',
    '        parsed: { style: "realistic", intent: "Recolour the shirt.", visual_prompt: "Internal description",',
    '          editing_plan: "Final: recolour only the shirt fabric to blue.", preserve: ["face", "logo"], avoid: ["logos", "text"], denoise: 0.72 } }',
    "    ]",
    "  };",
    "  window.__trace = trace;",
    "  window.__holdHistory = false;",
    "  window.__traceOff = false;",
    '  window.__lastPromptId = "";',
    "  window.__submissions = [];",
    "  const original = window.fetch.bind(window);",
    '  const json = value => new Response(JSON.stringify(value), { status: 200, headers: { "Content-Type": "application/json" } });',
    "  window.fetch = async (input, init) => {",
    '    const url = typeof input === "string" ? input : input.url;',
    '    if (url.includes("/mobile/config")) return json({ vlm_enabled: true, vlm_thinking: true, translate: true, presets: ["balanced","anatomy","lighting","strict","clean"], base_model: true, controlnet: [], lineart: true, vlm_timeout: 45, forecast: true, mask: true });',
    '    if (url.includes("/mobile/vlm-forecast")) return json({ available: true, prediction: "The sofa fabric turns teal while the room stays unchanged.", changes: ["Sofa turns teal"], risks: ["A little colour may spill onto the floor"], confidence: 0.78, duration_ms: 900 });',
    '    if (url.includes("/mobile/vlm-autotune")) return json({ available: true, denoise: 0.6, resolution: 768, speed: "balanced", structure: true, subject: true, preset: "balanced", rationale: "Small recolour.", confidence: 0.7, duration_ms: 500 });',
    '    if (url.includes("/mobile/vlm-review")) return json({ available: true, verdict: "warn", score: 78, summary: "The sleeve edge needs a closer look.", roles: [{ role: "anatomy", title: "Anatomy", summary: "The left sleeve looks tight.", findings: [{ category: "clothing_through_body", severity: "medium", region: "left sleeve", explanation: "The fabric clips the arm." }] }], model: "qwen2.5vl:3b", duration_ms: 900 });',
    '    if (url.includes("/mobile/report")) { const body = JSON.parse(init.body); (window.__reports = window.__reports || []).push(body); return json({ report: { id: "report-1", ...body } }); }',
    '    if (url.includes("/mobile/vlm-analyze")) return json({ available: true, analysis_id: "analysis-1", plan: trace.roles[2].parsed, trace, final_prompt: trace.final_prompt, denoise: 0.72, prompt_used: trace.prompt_used, translated: true, source_prompt: trace.source_prompt });',
    '    if (url.includes("/mobile/vlm-trace")) { if (window.__traceOff) return json({ available: false, prompt_id: new URL(url, location.href).searchParams.get("prompt_id") || "x", enabled: true, thinking: true }); const data = Object.assign({}, window.__trace, { prompt_id: new URL(url, location.href).searchParams.get("prompt_id") || "x" }); return json(data); }',
    '    if (url.includes("/upload/image")) return original(input, init);',
    '    if (url.includes("/prompt")) { const body = JSON.parse(init.body); window.__submissions.push(body); window.__lastPromptId = body.prompt_id; return json({ prompt_id: body.prompt_id }); }',
    '    if (url.includes("/history/")) { const promptId = url.split("/history/")[1].split("?")[0]; if (window.__holdHistory) return json({}); return json({ [promptId]: { status: { status_str: "success" }, outputs: { "13": { images: [{ filename: window.__fixtureName, type: "input" }] } } } }); }',
    '    if (url.includes("/queue")) return json({ queue_running: window.__holdHistory ? [[0, window.__lastPromptId]] : [], queue_pending: [] });',
    "    return original(input, init);",
    "  };",
    "})();",
].join("\n");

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
    await evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
}

async function setValue(selector, value) {
    await evaluate(`(() => { const node = document.querySelector(${JSON.stringify(selector)}); node.value = ${JSON.stringify(value)}; node.dispatchEvent(new Event("input", { bubbles: true })); node.dispatchEvent(new Event("change", { bubbles: true })); })()`);
}

async function setChecked(selector, checked) {
    await evaluate(`(() => { const node = document.querySelector(${JSON.stringify(selector)}); if (node.checked !== ${checked}) node.click(); })()`);
}

async function waitFor(expression, timeout = 8000) {
    const deadline = Date.now() + timeout;
    while (Date.now() < deadline) {
        if (await evaluate(expression)) return;
        await sleep(120);
    }
    throw new Error(`timeout: ${expression}`);
}

/* v1.0.4-beta auth: exercise the remote guard from loopback with a test header. */
function readAuthToken() {
    const candidates = [
        path.join(__dirname, "data", "auth-token.txt"),
        path.resolve(__dirname, "..", "..", "ComfyUI_windows_portable", "ComfyUI",
            "custom_nodes", "local_mobile_editor", "data", "auth-token.txt"),
        path.resolve(__dirname, "..", "..", "ComfyUI", "custom_nodes", "local_mobile_editor", "data", "auth-token.txt"),
    ];
    for (const file of candidates) {
        try { return fs.readFileSync(file, "utf8").trim(); } catch { }
    }
    return "";
}

async function requestStatus(pathname, headers = {}) {
    try {
        const response = await fetch(`${BASE}${pathname}`, { headers, cache: "no-store" });
        return response.status;
    } catch {
        return 0;
    }
}

async function testAuthGuard(token) {
    const reset = { "X-LCIM-Reset-Rate": "1" };
    await requestStatus("/mobile/auth/status", reset);
    const forced = { "X-LCIM-Force-Remote": "1" };
    const status = await (await fetch(`${BASE}/mobile/auth/status`, { headers: forced, cache: "no-store" })).json();
    assert(status.enabled === true, "auth guard should be enabled");
    assert(status.local === false, "force-remote should look non-local");
    assert((await requestStatus("/mobile/config", forced)) === 401, "missing token should be 401");
    assert((await requestStatus("/mobile/config", { ...forced, Authorization: "Bearer not-the-token" })) === 403, "bad token should be 403");
    assert((await requestStatus("/history", forced)) === 401, "root ComfyUI route should be protected");
    assert((await requestStatus("/mobile/app.js", forced)) === 200, "editor shell must load before unlock");
    assert((await requestStatus("/mobile/config", { ...forced, Origin: "https://evil.example" })) === 403, "foreign Origin should be 403");
    if (token) {
        assert((await requestStatus("/mobile/config", { ...forced, Authorization: `Bearer ${token}` })) === 200, "valid token should be 200");
        assert((await requestStatus(`/mobile/auth/status?token=${encodeURIComponent(token)}`, forced)) === 200, "query token should work for img/ws URLs");
    }
    // Brute force past the failure budget, then confirm the client is throttled.
    let limited = false;
    for (let index = 0; index < 30; index++) {
        const code = await requestStatus("/mobile/config", { ...forced, Authorization: `Bearer bad-${index}` });
        if (code === 429) { limited = true; break; }
    }
    assert(limited, "repeated bad tokens should trigger 429");
    await requestStatus("/mobile/auth/status", reset);
    console.log("PASS auth guard", { tokenChecked: Boolean(token) });
}

async function main() {
    const fixture = await uploadFixture();
    const userData = fs.mkdtempSync(path.join(os.tmpdir(), "lcim-cdp-"));
    const edge = spawn(EDGE, [
        "--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${userData}`,
        "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--disable-features=Translate",
        "about:blank",
    ], { stdio: "ignore" });
    try {
        for (let attempt = 0; attempt < 60; attempt++) {
            try { await connect(); break; } catch { await sleep(300); }
        }
        if (!ws) throw new Error("could not connect to Edge");
        await send("Page.enable");
        await send("Runtime.enable");
        await send("Log.enable");
        await send("Emulation.setDeviceMetricsOverride", { width: 393, height: 852, deviceScaleFactor: 2, mobile: true });
        await send("Page.addScriptToEvaluateOnNewDocument", { source: MOCK.replace("window.__fixtureName", JSON.stringify(fixture)) });
        await send("Page.navigate", { url: `${BASE}/mobile?e2e=1` });
        await waitFor("document.readyState === 'complete' && document.querySelector('#editor')");
        assert((await evaluate("document.documentElement.lang")) === "en", "default language is not English");
        await evaluate(`window.__fixtureName = ${JSON.stringify(fixture)}`);

        const errors = events.filter(event => event.method === "Runtime.exceptionThrown")
            .map(event => event.params.exceptionDetails.exception?.description || event.params.exceptionDetails.text);
        assert(errors.length === 0, `page errors: ${errors.join(" | ")}`);

        const { root } = await send("DOM.getDocument", { depth: -1 });
        const { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector: "#source-file" });
        await send("DOM.setFileInputFiles", { nodeId, files: [FIXTURE] });
        await waitFor("document.querySelectorAll('#image-list .image-item').length === 1");
        await evaluate("document.querySelector('#image-list .image-item img').click()");
        await waitFor("document.querySelector('#image-viewer').open", 4000, "source image viewer");
        const sourcePreview = await evaluate("document.querySelector('#image-list .image-item img').src");
        assert((await evaluate("document.querySelector('#image-viewer-image').src")) === sourcePreview, "viewer did not show the uploaded source");
        await click("#image-viewer-close");
        await waitFor("!document.querySelector('#image-viewer').open", 4000, "viewer close");
        await click("#mask-shrink");
        assert(/Paint a region/.test(await evaluate("document.querySelector('#toast').textContent")), "idle Shrink gave no feedback");
        assert((await evaluate("document.querySelector('#mask-coverage').textContent")).includes("No paint yet"), "idle coverage hint missing");

        const initialTool = await evaluate(`({
          quick: document.querySelector('#mask-quick-tools').hidden,
          tool: document.querySelector('#tools-open').dataset.tool })`);
        assert(initialTool.quick === true, "quick brush/eraser row should stay hidden until Brush is picked");
        assert(initialTool.tool === "move", `default tool is not Hand: ${initialTool.tool}`);
        await click("#tools-open");
        await waitFor("document.querySelector('#tools-dialog').open");
        const toolsShot = await send("Page.captureScreenshot", { format: "png" });
        fs.writeFileSync(path.join(OUTPUT, "tools-393.png"), Buffer.from(toolsShot.data, "base64"));
        await click('#tools-dialog [data-mask-tool="brush"]');
        assert(!(await evaluate("document.querySelector('#tools-dialog').open")), "picking Brush did not close the Tools sheet");
        const revealed = await evaluate(`({
          quick: document.querySelector('#mask-quick-tools').hidden,
          tool: document.querySelector('#tools-open').dataset.tool })`);
        assert(revealed.quick === false, "quick Brush/Eraser/Hand row did not appear");
        assert(revealed.tool === "brush", "picking Brush did not set the tool");

        const painted = await evaluate(`(async () => {
          const canvas = document.querySelector('#mask-canvas');
          const rect = canvas.getBoundingClientRect();
          const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
          const make = (type, x, y) => new PointerEvent(type, { bubbles: true, pointerId: 1, pointerType: 'touch', clientX: x, clientY: y, button: 0 });
          canvas.dispatchEvent(make('pointerdown', rect.left + rect.width * .3, rect.top + rect.height * .3));
          await wait(120);
          canvas.dispatchEvent(make('pointermove', rect.left + rect.width * .6, rect.top + rect.height * .6));
          await wait(120);
          canvas.dispatchEvent(make('pointerup', rect.left + rect.width * .6, rect.top + rect.height * .6));
          await wait(120);
          return { summary: document.querySelector('#mask-summary').textContent, cost: document.querySelector('#cost').textContent };
        })()`);
        assert(painted.summary.length > 0, "mask summary is empty");
        assert(/credit/.test(painted.cost), `cost chip missing: ${painted.cost}`);
        const maskLayout = await evaluate(`(() => { const zoom = document.querySelector('#mask-zoom'); const img = document.querySelector('#mask-image'); return { w: zoom.offsetWidth, h: zoom.offsetHeight, natural: img.naturalWidth }; })()`);
        assert(maskLayout.natural > 0 && maskLayout.w > 80 && maskLayout.h > 60, `mask layout collapsed: ${JSON.stringify(maskLayout)}`);
        await evaluate("document.querySelector('#mask-section').scrollIntoView({ block: 'start' })");
        await sleep(300);

        const maskPixels = () => evaluate(`(() => {
          const canvas = document.querySelector('#mask-canvas');
          const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
          let count = 0;
          for (let i = 3; i < data.length; i += 4) if (data[i] > 32) count++;
          return count;
        })()`);
        const paintedPixels = await maskPixels();
        assert(paintedPixels > 50, `mask was not painted: ${paintedPixels}`);
        assert(/Painted ~/.test(await evaluate("document.querySelector('#mask-refine-state').textContent")), "mask coverage feedback missing");
        assert(!(await evaluate("document.querySelector('#mask-shrink').disabled")), "Shrink button stayed disabled with a mask");
        await click("#mask-shrink");
        await sleep(200);
        assert(/Mask shrunk/i.test(await evaluate("document.querySelector('#toast').textContent")), "Shrink gave no visible feedback");
        const shrunkPixels = await maskPixels();
        assert(shrunkPixels > 0 && shrunkPixels < paintedPixels, `Shrink did not reduce the mask: ${paintedPixels} -> ${shrunkPixels}`);
        await click("#mask-grow");
        await sleep(200);
        const grownPixels = await maskPixels();
        assert(grownPixels > shrunkPixels, `Expand did not grow the mask: ${shrunkPixels} -> ${grownPixels}`);
        await click("#mask-undo");
        await sleep(150);
        assert((await maskPixels()) < grownPixels, "Undo did not restore the pre-expand mask");
        await click("#mask-redo");
        await sleep(150);
        assert((await maskPixels()) >= grownPixels, "Redo did not restore the expanded mask");

        const maskShot = await send("Page.captureScreenshot", { format: "png" });
        fs.writeFileSync(path.join(OUTPUT, "ui-mask-393.png"), Buffer.from(maskShot.data, "base64"));

        await click("#settings-open");
        await waitFor("document.querySelector('#settings-dialog').open");
        await click('[data-panel="vlm"]');
        await evaluate(`document.querySelector('[data-preset="anatomy"]').click()`);
        assert(await evaluate("document.querySelector('[data-preset=\"anatomy\"]').getAttribute('aria-pressed') === 'true'"), "preset not applied");
        await click("#settings-done");
        await waitFor("!document.querySelector('#settings-dialog').open");

        await evaluate("document.querySelector('.tab-select').dispatchEvent(new MouseEvent('dblclick', { bubbles: true }))");
        await waitFor("document.querySelector('#rename-dialog').open");
        await evaluate("document.querySelector('#rename-input').value = 'Chan dung'");
        await evaluate("document.querySelector('#rename-dialog form').requestSubmit(document.querySelector('#rename-save'))");
        await sleep(250);
        assert((await evaluate("document.querySelector('.tab-select .tab-label').textContent")) === "Chan dung", "rename failed");

        await click("#settings-open");
        await click('[data-panel="vlm"]');
        await setChecked("#set-approve", true);
        await evaluate(`document.querySelector('[data-panel="vlm"]').click()`);
        await click("#settings-done");
        await setValue("#prompt", "Doi mau ao thanh xanh");
        await evaluate("(() => { const node = document.querySelector('#vlm-strength'); if (!node.checked) node.click(); })()");
        await evaluate("window.__holdHistory = true");
        await click("#run");
        await waitFor("document.querySelector('#approve-dialog').open", 15000);
        assert(/Final: recolour/.test(await evaluate("document.querySelector('#approve-prompt').value")), "approval prompt missing plan");
        await click("#approve-run");
        await waitFor("window.__submissions.length === 1", 10000);
        const graph = await evaluate("window.__submissions[0].prompt");
        assert(graph["20"] && graph["21"] && graph["22"], "masked graph nodes missing");
        assert(graph["11"].class_type === "KSampler", "masked graph did not use KSampler");
        assert(graph["11"].inputs.denoise <= 0.73, `denoise not applied: ${graph["11"].inputs.denoise}`);
        assert(graph["11"].inputs.latent_image[0] === "22", "noise mask not wired");

        await click("#progress-toggle");
        const hiddenProgress = await evaluate(`({
          stop: document.querySelector('#stop-run').hidden,
          details: document.querySelector('#progress-details').hidden,
          run: document.querySelector('#run').textContent })`);
        assert(hiddenProgress.stop && hiddenProgress.details, `progress toggle did not hide stop/status: ${JSON.stringify(hiddenProgress)}`);
        assert(!/Processing/.test(hiddenProgress.run), `run label still says processing: ${hiddenProgress.run}`);
        await click("#progress-toggle");
        assert(!(await evaluate("document.querySelector('#stop-run').hidden")), "stop button did not come back");

        await evaluate("window.__traceOff = true");
        await waitFor("!document.querySelector('#vlm-open-result').hidden");
        await click("#vlm-open-result");
        await waitFor("document.querySelectorAll('#vlm-roles .vlm-role').length === 3");
        const requestBox = await evaluate(`(() => {
          const box = document.querySelector('#vlm-request');
          return { inBody: Boolean(box.closest('#vlm-body')), hidden: box.hidden, open: box.open,
            text: box.querySelector('#vlm-request-text').textContent };
        })()`);
        assert(requestBox.inBody && !requestBox.hidden, `original request is not inside the reasoning scroll: ${JSON.stringify(requestBox)}`);
        assert(requestBox.open === false, "original request should start collapsed");
        assert(requestBox.text.includes("Doi mau ao"), `original request text missing: ${requestBox.text}`);
        await evaluate("(() => { const d = document.querySelectorAll('#vlm-roles .vlm-role')[1].querySelector('details.vlm-detail'); d.open = true; })()");
        await sleep(2800);
        const detail = await evaluate(`(() => {
          const card = document.querySelectorAll('#vlm-roles .vlm-role')[1];
          const details = [...card.querySelectorAll('details.vlm-detail')];
          return { open: details.map(d => d.open), text: details.map(d => d.querySelector('pre').textContent) };
        })()`);
        assert(detail.open[0] === true, "reasoning detail closed on its own");
        assert(detail.text[0].includes("Change the shirt"), "role input is empty");
        assert(detail.text.some(value => value.length > 0), "raw response is empty");
        // Simulate the server not having copied the analysis trace onto the job id yet.
        // The analysis content must stay on screen for the whole run, not collapse.
        await sleep(1400);
        const stillThere = await evaluate(`({
          roles: document.querySelectorAll('#vlm-roles .vlm-role').length,
          empty: !document.querySelector('#vlm-empty').hidden,
          status: document.querySelector('#vlm-status').dataset.state })`);
        assert(stillThere.roles === 3 && !stillThere.empty, `reasoning collapsed during the run: ${JSON.stringify(stillThere)}`);
        await click("#vlm-close");

        await evaluate("window.__holdHistory = false");
        await waitFor("!document.querySelector('#result-view').hidden", 15000);
        await click('.compare button[data-view=before]');
        assert((await evaluate("document.querySelector('#result-image').src")).includes("type=input"), "before view did not show the source image");
        await click('.compare button[data-view=after]');
        assert(/filename|blob:/.test(await evaluate("document.querySelector('#result-image').src")), "after view did not restore the result");

        const bottomPad = parseInt(await evaluate("getComputedStyle(document.querySelector('.layout')).paddingBottom"), 10);
        assert(bottomPad >= 900, `result bottom space was not tripled: ${bottomPad}px`);
        await setChecked("#vlm-roles", false);
        assert((await evaluate("document.querySelector('#vlm-status').dataset.state")) === "off", "VLM roles off was not reflected");
        assert(!(await evaluate("document.querySelector('#forecast-card').hidden")), "forecast disappeared when VLM roles were off");
        await setChecked("#vlm-roles", true);

        await click("#quality-review");
        await waitFor("document.querySelector('#quality-state strong')", 8000, "quality review");
        assert(/Review needed/.test(await evaluate("document.querySelector('#quality-state strong').textContent")), "quality verdict missing");

        await click("#report-open");
        await waitFor("document.querySelector('#report-dialog').open");
        await evaluate("document.querySelector('#report-categories input').click()");
        await evaluate("document.querySelector('#report-form').requestSubmit(document.querySelector('#report-form .run'))");
        await waitFor("window.__reports && window.__reports.length === 1", 8000, "report saved");
        assert((await evaluate("window.__reports[0].categories.length")) >= 1, "report categories missing");

        await click("#edit-mode");
        await waitFor("document.querySelector('#edit-mode-dialog').open");
        await click('[data-edit-choice="direct"]');
        assert((await evaluate("document.querySelector('#edit-mode').textContent")) === "D", "mode badge did not switch to D");
        assert((await evaluate("getComputedStyle(document.querySelector('#mask-section')).display")) === "none", "direct mode did not hide the mask tools");
        assert((await evaluate("getComputedStyle(document.querySelector('#forecast-card')).display")) === "none", "direct mode did not hide the forecast");
        await click("#edit-mode");
        await waitFor("document.querySelector('#edit-mode-dialog').open");
        await click('[data-edit-choice="manual"]');
        assert((await evaluate("document.querySelector('#edit-mode').textContent")) === "M", "mode badge did not switch back to M");
        assert((await evaluate("getComputedStyle(document.querySelector('#mask-section')).display")) !== "none", "manual mode did not restore the mask tools");

        await click("#settings-open");
        await waitFor("document.querySelector('#settings-dialog').open");
        await click('[data-panel="general"]');
        assert(await evaluate("Boolean(document.querySelector('#bg-file') && document.querySelector('#set-app-bg') && document.querySelector('#set-bg-x') && document.querySelector('#set-bg-y') && document.querySelector('#set-bg-zoom') && document.querySelector('#bg-reset'))"), "background controls missing");
        const { root: bgRoot } = await send("DOM.getDocument", { depth: -1 });
        const { nodeId: bgNode } = await send("DOM.querySelector", { nodeId: bgRoot.nodeId, selector: "#bg-file" });
        await send("DOM.setFileInputFiles", { nodeId: bgNode, files: [FIXTURE] });
        await waitFor("settings.appBg === true && document.body.classList.contains('has-app-bg')", 10000, "app background not applied");
        await evaluate("(() => { const node = document.querySelector('#set-bg-x'); node.value = 12; node.dispatchEvent(new Event('input', { bubbles: true })); })()");
        assert((await evaluate("settings.bgX")) === 12, "background X did not save");
        await click("#bg-reset");
        assert((await evaluate("settings.bgX")) === 0, "background reset failed");
        await click("#bg-remove");
        await waitFor("settings.appBg === false && !document.body.classList.contains('has-app-bg')", 8000, "background remove");
        await click("#settings-done");

        await click("#edit-mode");
        await waitFor("document.querySelector('#edit-mode-dialog').open");
        await click('[data-edit-choice="text"]');
        assert((await evaluate("document.querySelector('#edit-mode').textContent")) === "T", "mode badge did not switch to T");
        assert((await evaluate("getComputedStyle(document.querySelector('#source-section')).display")) === "none", "text mode did not hide the source card");
        assert((await evaluate("getComputedStyle(document.querySelector('#mask-section')).display")) === "none", "text mode did not hide the mask card");
        assert((await evaluate("getComputedStyle(document.querySelector('#request-section')).display")) === "none", "text mode did not hide the request card");
        assert((await evaluate("getComputedStyle(document.querySelector('#t2i-inline')).display")) !== "none", "text mode did not show the inline canvas controls");
        assert((await evaluate("document.querySelectorAll('#t2i-inline-ratio option').length")) >= 5, "text mode ratio options missing");
        await click("#edit-mode");
        await waitFor("document.querySelector('#edit-mode-dialog').open");
        await click('[data-edit-choice="manual"]');
        assert((await evaluate("document.querySelector('#edit-mode').textContent")) === "M", "mode badge did not return to M after text mode");
        assert((await evaluate("getComputedStyle(document.querySelector('#source-section')).display")) !== "none", "manual mode did not restore the source card");

        await setValue("#export-format", "jpg");
        await click("#download");
        await sleep(300);

        await send("Emulation.setDeviceMetricsOverride", { width: 320, height: 700, deviceScaleFactor: 2, mobile: true });
        await sleep(300);
        const overflow = await evaluate("document.documentElement.scrollWidth - innerWidth");
        assert(overflow <= 1, `horizontal overflow: ${overflow}`);

        const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
        const output = path.join(OUTPUT, "ui-test-320.png");
        fs.writeFileSync(output, Buffer.from(shot.data, "base64"));
        console.log("PASS ui test", { output });
        await testAuthGuard(readAuthToken());
    } finally {
        try { ws?.close(); } catch { }
        edge.kill();
        await sleep(300);
        try { fs.rmSync(userData, { recursive: true, force: true }); } catch { }
    }
}

main().catch(error => { console.error("FAIL", error); process.exitCode = 1; });
