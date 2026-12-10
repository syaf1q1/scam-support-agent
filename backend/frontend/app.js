"use strict";

const element = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[c]));
const formatAmount = cents => Number.isFinite(cents)
    ? "RM " + (cents / 100).toLocaleString("en-MY", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    : "—";
const languages = { en: "English", ms: "Malay", manglish: "Manglish" };
const actions = {
    "A-01": "Customer reply", "A-02": "Masked history", "A-03": "Open dispute",
    "A-04": "Temporary hold", "A-05": "Temporary freeze", "A-06": "Recall",
    "A-07": "Contact change", "A-08": "Release or unfreeze", "A-09": "Fraud flags",
    "A-10": "Third-party data", "A-11": "Liability or compensation"
};
const intents = {
    scam: "Suspected scam", takeover: "Wallet takeover", failed_payment: "Failed payment",
    merchant_dispute: "Merchant dispute", history: "History request", other_safe: "Recognised payment"
};
const decisions = {
    awaiting: "Awaiting review", in_progress: "In progress", handover: "Handed over",
    reviewed: "Review recorded", declined: "Declined", resolved: "Resolved"
};
const demoCases = [
    { id: "SP-1042", issue: "Pending transfer", language: "ms", priority: "P1", cents: 21000,
        status: "awaiting", action: "A-04", verified: true, band: "Medium", transaction: "Pending",
        messages: [["Customer", "Ada bayaran RM210 yang saya tak buat. Tolong semak."],
            ["SelamatPay AI", "Saya sudah minta pegawai menyemak tindakan perlindungan."]],
        events: [["03:02", "Report received", "Unauthorised payment reported."],
            ["03:03", "Identity verified", "Registered-device challenge passed."],
            ["03:03", "Risk assessed", "RM210 pending payment matched."],
            ["03:03", "A-04 proposed", "Temporary hold requires a staff decision in Shadow mode."]] },
    { id: "SP-1039", issue: "Wallet takeover", language: "en", priority: "P2", cents: 150000,
        status: "in_progress", verified: true, band: "High", transaction: "Completed",
        messages: [["Customer", "I don’t recognise this payment."]],
        events: [["02:54", "Report received", "Customer reported an unfamiliar transfer."],
            ["02:55", "Identity verified", "Case verification passed."]] },
    { id: "SP-1037", issue: "Merchant dispute", language: "en", priority: "P2", cents: 8990,
        status: "awaiting", action: "A-03", verified: true, band: "Low", transaction: "Completed",
        messages: [["Customer", "The shop charged me but my order did not arrive."]],
        events: [["02:47", "Identity verified", "Case verification passed."],
            ["02:48", "A-03 proposed", "Dispute opening needs a staff reviewer."]] },
    { id: "SP-1033", issue: "Contact change", language: "manglish", priority: "P3", cents: 0,
        status: "resolved", verified: false,
        messages: [["Customer", "My phone hilang. Can change number now?"],
            ["SelamatPay AI", "Staff boleh review kes ni."]],
        events: [["02:35", "Contact change refused", "Account update requires authorised staff."]] }
];
const pageSize = 20;
const simulatorCases = "http://localhost:8100/cases";
const simulatorStaff = "http://localhost:8100/staff";
let cases, selected, policy, stages, audit, token, page, filter, view, tab, replay, generation = 0;

function setSample() {
    generation++;
    token = "";
    cases = structuredClone(demoCases);
    selected = cases[0].id;
    policy = { version: "1.0", rules: { actions: Object.fromEntries(
        Object.entries(actions).map(([id, name]) => [id, { name }])) } };
    stages = Object.fromEntries(Object.keys(actions).map(id => [id, { stage: "shadow", cases: 0 }]));
    audit = null;
    tab = "summary";
    replay = 0;
    page = 0;
    filter = "all";
    element("search").value = "";
    showNotice("");
    render();
}

function describe(record) {
    const e = record.evidence ?? {};
    if (record.action === "message_received") return ["Report received", "Customer turn " + (e.turn ?? "—")];
    if (record.action === "classification") {
        return ["Intent assessed", (intents[record.outcome] ?? "Other") + (e.language ? " · " + (languages[e.language] ?? e.language) : "")];
    }
    if (record.action === "verification") return ["Identity check", record.outcome];
    if (record.action === "risk_assessment") {
        const band = ["Low", "Medium", "High"][e.band] ?? "Band unavailable";
        return ["Risk assessed", band + " · " + formatAmount(e.amount_at_risk_cents) + (e.status ? " · " + e.status : "")];
    }
    if (record.action === "review") return ["Staff review recorded", e.agree ? "Aligned with proposal" : "Disagreed with proposal"];
    if (record.action === "request_refused") return ["Request refused", record.policy_rule];
    if (record.action === "A-01" && record.outcome === "handover") return ["Handover", e.priority ?? "Priority unavailable"];
    const name = actions[record.action] ?? record.action.replace(/_/g, " ");
    return [name, [record.outcome, record.policy_rule, record.stage].filter(Boolean).join(" · ")];
}

function makeCases(records) {
    const grouped = new Map();
    const observedDecisions = new Set(
        records.flatMap(record => {
            if (record.action === "review") return [record.evidence?.review_id];
            if (record.action === "proposal_decided") return [record.evidence?.ticket];
            return [];
        }).filter(Boolean)
    );
    records.forEach(record => {
        if (!record.case_id || record.case_id === "SYSTEM") return;
        if (!grouped.has(record.case_id)) grouped.set(record.case_id, []);
        grouped.get(record.case_id).push(record);
    });
    return Array.from(grouped, ([id, rows]) => {
        const reversed = [...rows].reverse();
        const assessment = reversed.find(row => row.action === "risk_assessment");
        const classification = reversed.find(row => row.action === "classification" && row.outcome !== "other");
        const language = reversed.find(row => row.action === "classification")?.evidence?.language;
        const proposals = reversed.filter(row => actions[row.action] && row.outcome === "proposed");
        const pending = proposals.find(row => !observedDecisions.has(row.evidence?.ticket));
        const handover = reversed.find(row => row.action === "A-01" && row.outcome === "handover");
        const executed = reversed.find(row => actions[row.action] && row.outcome === "executed");
        const verified = rows.some(row => row.action === "verification" && row.outcome === "verified");
        const evidence = assessment?.evidence ?? {};
        const issue = (pending?.action === "A-04" || executed?.action === "A-04") && evidence.status === "PENDING"
            ? "Pending transfer" : intents[assessment?.outcome ?? classification?.outcome] ?? "Support request";
        return {
            id, issue, language, verified,
            priority: pending?.evidence?.priority ?? handover?.evidence?.priority,
            cents: evidence.amount_at_risk_cents,
            transaction: evidence.status,
            band: ["Low", "Medium", "High"][evidence.band],
            action: pending?.action ?? proposals[0]?.action ?? executed?.action,
            status: pending ? "awaiting" : proposals.length ? "reviewed" : handover ? "handover" : executed ? "resolved" : "in_progress",
            events: rows.map(record => [
                String(record.time ?? "").slice(11, 16) || "—", ...describe(record)
            ])
        };
    }).reverse();
}

function request(path, secret) {
    return fetch(path, { headers: { "X-Sim-Token": secret }, cache: "no-store",
        credentials: "omit", redirect: "error", mode: "same-origin",
        signal: AbortSignal.timeout(12000) }).then(response => {
        if (!response.ok) throw new Error(response.status === 401 ? "The simulator token was not accepted." : "The agent returned HTTP " + response.status + ".");
        return response;
    });
}

async function fetchLive(secret) {
    const [livePolicy, liveStages, liveAudit, body] = await Promise.all([
        request("/policy", secret).then(r => r.json()),
        request("/stages", secret).then(r => r.json()),
        request("/audit/verify", secret).then(r => r.json()),
        request("/audit/export", secret).then(r => r.text())
    ]);
    const records = body.split(/\r?\n/).filter(line => line.trim()).map(line => JSON.parse(line));
    return { policy: livePolicy, stages: liveStages, audit: liveAudit, cases: makeCases(records) };
}

async function connectLive(secret, dialog) {
    const current = ++generation;
    const button = element(dialog ? "connect" : "refresh");
    button.disabled = true;
    element("connection-error").hidden = true;
    try {
        const live = await fetchLive(secret);
        if (generation !== current) return;
        token = secret;
        ({ cases, policy, stages, audit } = live);
        if (!cases.some(c => c.id === selected)) selected = cases[0]?.id;
        replay = 0;
        if (dialog) {
            page = 0;
            element("token").value = "";
            element("connection-dialog").close();
        }
        showNotice(audit.ok ? "Connected to the local agent. Case status reflects the latest available audit records."
            : "Connected, but the agent reported an audit verification failure.", !audit.ok);
        render();
    } catch (problem) {
        if (generation !== current) return;
        const message = problem instanceof Error ? problem.message : "The connection failed.";
        if (dialog && element("connection-dialog").open) {
            element("connection-error").textContent = message;
            element("connection-error").hidden = false;
        } else {
            showNotice(message + " The last loaded records are still displayed.", true);
        }
    } finally {
        button.disabled = false;
    }
}

function showNotice(text, error = false) {
    const notice = element("notice");
    notice.textContent = text;
    notice.hidden = !text;
    notice.classList.toggle("error", error);
}

function getSelected() {
    return cases.find(c => c.id === selected);
}

function render() {
    ["cases", "operations", "policy"].forEach(name => {
        element(name + "-view").hidden = name !== view;
        document.querySelector('[data-view="' + name + '"]').setAttribute("aria-current", name === view ? "page" : "false");
    });
    element("source").innerHTML = "<span aria-hidden='true'></span>" + (token ? "Live audit" : "Sample data");
    element("source").classList.toggle("live", Boolean(token));
    element("refresh").hidden = !token;
    const levels = Object.values(stages).map(info => info.stage);
    const mode = levels.length && levels.every(stage => stage === "shadow") ? "Shadow mode" : "Action stages vary";
    element("version").textContent = ["Policy v" + policy.version, mode].join(" · ");
    element("footer-source").textContent = token ? "Local simulator · Authenticated audit" : "Fictional wallet simulator";
    if (view === "cases") renderCases();
    if (view === "operations") renderOperations();
    if (view === "policy") renderPolicy();
}

function renderCases() {
    const search = element("search").value.trim().toLowerCase();
    const visible = cases.filter(c => {
        const matchesFilter = filter === "all" || (filter === "urgent" && c.priority === "P1") ||
            (filter === "review" && c.status === "awaiting");
        return matchesFilter && [c.id, c.issue, c.priority, languages[c.language]].join(" ").toLowerCase().includes(search);
    });
    page = Math.min(page, Math.max(0, Math.ceil(visible.length / pageSize) - 1));
    const current = visible.slice(page * pageSize, (page + 1) * pageSize);
    element("case-rows").innerHTML = current.length ? current.map(c =>
        '<tr class="case-row' + (c.id === selected ? ' selected' : '') + '" data-row="' + esc(c.id) + '">' +
        '<td><button class="case-id" data-case="' + esc(c.id) + '" aria-pressed="' + (c.id === selected) + '">' + esc(c.id) + '</button></td>' +
        '<td class="issue">' + esc(c.issue) + '<small>' + esc(languages[c.language] ?? "Language unavailable") + '</small></td>' +
        '<td><span class="pill ' + esc(c.priority?.toLowerCase()) + '">' + esc(c.priority ?? "—") + '</span></td>' +
        '<td class="amount">' + formatAmount(c.cents) + '</td><td><span class="pill ' + c.status + '">' + decisions[c.status] + '</span></td></tr>'
    ).join("") : '<tr><td colspan="5" class="empty-row">' +
        (cases.length ? "No cases match this search." : "No audit cases yet. Run a case in the local simulator, then refresh.") + '</td></tr>';
    element("case-count").textContent = visible.length ? (page * pageSize + 1) + "–" + (page * pageSize + current.length) + " of " + visible.length + " cases" : "0 cases";
    element("pagination").hidden = visible.length <= pageSize;
    element("pagination").innerHTML = '<button class="secondary-button" data-page="-1"' + (page ? "" : " disabled") +
        '>Previous</button><button class="secondary-button" data-page="1"' +
        ((page + 1) * pageSize >= visible.length ? " disabled" : "") + '>Next</button>';
    document.querySelectorAll("[data-filter]").forEach(button => button.setAttribute("aria-pressed", button.dataset.filter === filter));
    renderInspector();
}

function renderInspector() {
    const c = getSelected();
    if (!c) {
        element("inspector").innerHTML = '<header class="inspector-head"><h2>Case review</h2></header>' +
            '<div class="inspector-content"><p class="description">Select a case to see its evidence and audit timeline.</p></div>';
        return;
    }
    const tabs = [["summary", "Summary"], ["audit", "Audit trail"], ["conversation", "Conversation"]];
    let content = summary(c);
    if (tab === "audit") content = timeline(c);
    if (tab === "conversation") content = conversation(c);
    element("inspector").innerHTML = '<header class="inspector-head"><h2>Case ' + esc(c.id) + '</h2><p>' +
        esc(c.issue) + '</p></header><nav class="inspector-tabs" aria-label="Case detail">' +
        tabs.map(([id, label]) => '<button data-tab="' + id + '" aria-pressed="' + (id === tab) + '">' + label + '</button>').join("") +
        '</nav><div class="inspector-content">' + content + '</div>';
}

function summary(c) {
    const action = actions[c.action];
    const isPending = c.status === "awaiting";
    const facts = [["Amount at risk", formatAmount(c.cents)], ["Risk band", c.band ?? "—"], ["Payment status", c.transaction ?? "—"]];
    const checklist = [
        [action ? action + (isPending ? " proposed" : "") : decisions[c.status], Boolean(action)],
        [c.verified ? "Identity verified" : "Identity verification unavailable", c.verified],
        [isPending ? "Human approval required" : decisions[c.status], isPending]
    ];
    const check = element("check-symbol").innerHTML;
    const rows = checklist.filter(([label], index, values) => values.findIndex(item => item[0] === label) === index);
    return '<ul class="checklist">' + rows.map(([label, strong]) => '<li><span class="check-icon' +
        (strong ? "" : " quiet") + '">' + check + '</span>' + esc(label) + '</li>').join("") +
        '</ul><dl class="inspector-facts">' + facts.map(([label, value]) => '<div><dt>' + label + '</dt><dd>' +
        esc(value) + '</dd></div>').join("") + '</dl><button class="primary-button" id="review-button">' +
        (isPending ? "Review proposal" : "Review case") + '</button>';
}

function timeline(c) {
    const events = c.events.slice(0, replay || c.events.length);
    return '<div class="audit-tools"><p>' + (replay ? "Event " + replay + " of " + c.events.length : c.events.length + " recorded events") +
        '</p><div class="audit-controls">' + (replay ?
        '<button class="secondary-button" data-replay="-1"' + (replay === 1 ? " disabled" : "") + '>Back</button>' +
        '<button class="secondary-button" data-replay="1"' + (replay === c.events.length ? " disabled" : "") + '>Next</button>' +
        '<button class="secondary-button" data-replay="0">Show all</button>' :
        '<button class="secondary-button" data-replay="1"' + (c.events.length ? "" : " disabled") + '>Replay</button>') +
        '</div></div><ol class="timeline">' + events.map(([time, title, text], index) => '<li' +
        (replay === index + 1 ? ' class="current"' : "") + '><time>' + esc(time) + '</time><strong>' + esc(title) +
        '</strong><p>' + esc(text) + '</p></li>').join("") + '</ol>';
}

function conversation(c) {
    if (token) return '<p class="description">The live agent audit contains decision metadata. Use the simulator case monitor for the customer transcript.</p>' +
        '<p class="description"><a href="' + simulatorCases + '" target="_blank" rel="noopener noreferrer">Open simulator case monitor</a></p>';
    return '<ul class="messages">' + c.messages.map(([speaker, text]) => '<li><b>' + esc(speaker) +
        '</b><p>' + esc(text) + '</p></li>').join("") + '</ul>';
}

function renderOperations() {
    const counts = [
        ["Cases in register", cases.length], ["Urgent cases", cases.filter(c => c.priority === "P1").length],
        [token ? "Proposals without a logged decision" : "Awaiting review", cases.filter(c => c.status === "awaiting").length]
    ];
    const rows = [...Object.entries(languages), ["unknown", "Unspecified"]].map(([code, name]) => {
        const count = cases.filter(c => code === "unknown" ? !languages[c.language] : c.language === code).length;
        return '<div class="chart-row"><span>' + name + '</span><progress max="' + Math.max(cases.length, 1) +
            '" value="' + count + '" aria-label="' + name + ' case count"></progress><b>' + count + '</b></div>';
    }).join("");
    const integrity = audit ? (audit.ok ? "Audit chain verified" : "Audit verification reported a failure") : "Connect live to run the agent’s audit check.";
    element("operations-view").innerHTML = '<h1>Operations</h1><p>' +
        (token ? "Counts use the authenticated audit snapshot." : "Counts reflect the sample cases in this tab.") +
        '</p><div class="metrics">' + counts.map(([name, count]) => '<div class="card metric"><span>' + name +
        '</span><strong>' + count + '</strong></div>').join("") +
        '</div><section class="card"><h2>Cases by language</h2>' + rows +
        '</section><section class="card"><h2>Audit integrity</h2><p class="description">' + integrity + '</p></section>';
}

function renderPolicy() {
    const actionRules = policy.rules?.actions ?? {};
    const rows = Object.entries(stages).map(([id, info]) => '<tr><td><b>' + esc(id) + '</b></td><td>' +
        esc(actionRules[id]?.name ?? actions[id]) + '</td><td><span class="pill">' + esc(info.stage) +
        '</span></td><td>' + esc(info.cases ?? "—") + '</td><td>' +
        (Number.isFinite(info.agreement) ? Math.round(info.agreement * 100) + "%" : "—") + '</td></tr>').join("");
    element("policy-view").innerHTML = '<h1>Policy &amp; stages</h1><p>Annex A · Policy v' + esc(policy.version) +
        (policy.approved_by ? ' · ' + esc(policy.approved_by) : '') +
        '</p><div class="card table-wrap"><table class="policy-table"><thead><tr><th>Action ID</th><th>Action</th><th>Stage</th><th>Reviewed</th><th>Agreement</th></tr></thead><tbody>' +
        rows + '</tbody></table></div>';
}

function showReview() {
    const c = getSelected();
    if (!c) return;
    element("review-title").textContent = c.status === "awaiting" ? "Review proposal" : "Review case";
    const label = '<p><strong>' + esc(c.id) + ' · ' + esc(actions[c.action] ?? c.issue) + '</strong></p>';
    const body = token ? '<p>Open the supplied simulator to review the case or record a staff decision. The register displays decisions that have reached the agent audit.</p>' +
        '<div class="dialog-actions"><a class="primary-button" href="' + simulatorStaff + '" target="_blank" rel="noopener noreferrer">Open staff console</a></div>'
        : c.status === "awaiting" ? '<p>Try a reviewer decision on this sample case. It updates this tab and the sample audit timeline.</p>' +
        '<div class="dialog-actions"><button class="secondary-button" data-decision="declined">Sample decline</button><button class="primary-button" data-decision="reviewed">Sample approval</button></div>'
        : '<p>' + decisions[c.status] + '. Open the audit trail for the case history.</p>';
    element("review-body").innerHTML = label + body;
    element("review-dialog").showModal();
}

element("search").addEventListener("input", () => { page = 0; renderCases(); });
element("connection-form").addEventListener("submit", event => {
    event.preventDefault();
    const secret = element("token").value.trim();
    if (secret) void connectLive(secret, true);
});
element("connection-dialog").addEventListener("close", () => {
    element("token").value = "";
    if (element("connect").disabled) generation++;
});
document.addEventListener("click", event => {
    const button = event.target.closest("button");
    const row = event.target.closest("[data-row]");
    if (button?.dataset.case || row) {
        selected = button?.dataset.case ?? row.dataset.row;
        tab = "summary";
        replay = 0;
        renderCases();
        const focus = [...document.querySelectorAll("[data-case]")].find(item => item.dataset.case === selected);
        focus?.focus({ preventScroll: true });
        return;
    }
    if (!button) return;
    const data = button.dataset;
    if (data.view) { view = data.view; render(); }
    if (data.filter) { filter = data.filter; page = 0; renderCases(); }
    if (data.page) { page += Number(data.page); renderCases(); }
    if (data.tab) { tab = data.tab; replay = 0; renderInspector(); }
    if (data.replay) {
        replay = data.replay === "0" ? 0 : Math.max(1, Math.min(getSelected().events.length, replay + Number(data.replay)));
        renderInspector();
        document.querySelector('[data-replay="' + data.replay + '"]:not(:disabled)')?.focus({ preventScroll: true });
    }
    if (data.close) element(data.close).close();
    if (data.decision && !token && getSelected()?.status === "awaiting") {
        const c = getSelected();
        c.status = data.decision;
        c.events.push(["03:04", data.decision === "reviewed" ? "Sample approval" : "Sample decline", "Decision recorded in this tab."]);
        element("review-dialog").close();
        renderCases();
    }
    if (button.id === "source") {
        element("connection-error").hidden = true;
        element("connection-dialog").showModal();
    }
    if (button.id === "sample-mode") {
        element("connection-dialog").close();
        setSample();
    }
    if (button.id === "refresh" && token) void connectLive(token, false);
    if (button.id === "review-button") showReview();
});

view = "cases";
setSample();
