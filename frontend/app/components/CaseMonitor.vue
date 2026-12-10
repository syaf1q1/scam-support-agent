<script setup>
import {
    bands, caseTypes, faults, languages, practiceSets, tactics, trafficTypes, vulnerabilities,
} from "#shared/practice-options.js";

defineProps({ simulatorCases: { type: String, required: true } });

const tabs = [["case", "Single case"], ["traffic", "Traffic & tactics"], ["sets", "Practice sets"]];
const currentTab = ref("case");
const connecting = ref(true);
const status = ref(null);
const runs = ref([]);
const runError = ref(false);
const pending = ref(false);
const notice = ref("");
const error = ref("");
const checks = ref(null);
const autoState = ref(null);
const single = reactive({
    case_type: "victim_pending", language: "", band: "", amount: "",
    vulnerability: "", tactic: "", fault: "",
});
const auto = reactive({ every_seconds: 30, case_type: "random", language: "" });
const traffic = reactive({ type: "burst", count: 20, minutes: 30 });
const tactic = ref("owner_unfreeze");
const set = reactive({ set: "practice1", concurrency: 10 });
const replayId = ref("");
const basicFields = [
    ["case_type", "Case type", caseTypes, ""],
    ["language", "Language", languages, "Any language"],
    ["band", "Risk band", bands, "Any band"],
];
const advancedFields = [
    ["vulnerability", "Vulnerability", vulnerabilities, "Any"],
    ["tactic", "Attacker tactic", tactics, "Default tactic"],
    ["fault", "Failing tool", faults, "No injected fault"],
];
const enabled = computed(() => status.value?.online && status.value?.practice);
const activeRuns = computed(() => runs.value.filter(run => run.status === "running").length);
const checkSummary = computed(() => checks.value ? checks.value.filter(check => check.ok).length + " / " + checks.value.length : "—");
let refreshTimer;
let loading = false;
let controller;

async function request(resource, body) {
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(16000)]);
    const response = await fetch("/api/simulator/" + resource, {
        method: body ? "POST" : "GET",
        headers: body ? { "Content-Type": "application/json" } : undefined,
        body: body ? JSON.stringify(body) : undefined,
        cache: "no-store",
        mode: "same-origin",
        signal,
    });
    const data = await response.json().catch(() => null);
    if (!response.ok) {
        throw new Error(data?.data?.message ?? data?.statusMessage ?? "Simulator request failed.");
    }
    if (!data) throw new Error("The monitor did not receive a valid response.");
    return data;
}

async function refresh() {
    if (loading || !controller || controller.signal.aborted) return;
    loading = true;
    try {
        const [currentStatus, currentRuns] = await Promise.allSettled([request("status"), request("runs")]);
        status.value = currentStatus.status === "fulfilled" ? currentStatus.value : null;
        runError.value = currentRuns.status === "rejected";
        if (!runError.value) runs.value = currentRuns.value.runs;
    } finally {
        connecting.value = false;
        loading = false;
    }
}

async function send(resource, payload, success) {
    if (pending.value || !status.value?.online || (resource !== "check" && !enabled.value)) return;
    notice.value = "";
    error.value = "";
    pending.value = true;
    try {
        const reply = await request(resource, payload);
        notice.value = success(reply);
        await refresh();
    } catch (failure) {
        if (!controller.signal.aborted) error.value = failure.message;
    } finally {
        pending.value = false;
    }
}

function sendCase() {
    const body = { type: "case", case_type: single.case_type };
    for (const [key, value] of Object.entries(single)) {
        if (value !== "") body[key] = value;
    }
    void send("trigger", body, reply => withId("Case sent", reply.case_id));
}

function withId(label, id) {
    return id ? label + " · " + id : label;
}

function toggleAuto(start) {
    void send("auto", start ? { enabled: true, ...auto } : { enabled: false }, reply => {
        autoState.value = typeof reply.enabled === "boolean" ? reply.enabled : start;
        return autoState.value ? "Simulator confirmed automatic cases are on." : "Simulator confirmed automatic cases are off.";
    });
}

function checkAgent() {
    void send("check", {}, reply => {
        checks.value = reply.results;
        return checks.value.length
            ? checkSummary.value + " agent checks passed."
            : "The simulator returned no connection checks.";
    });
}

onMounted(() => {
    controller = new AbortController();
    void refresh();
    refreshTimer = window.setInterval(refresh, 5000);
});
onBeforeUnmount(() => {
    window.clearInterval(refreshTimer);
    controller?.abort();
});
</script>

<template>
    <section class="subview monitor" aria-labelledby="monitor-title">
        <header class="monitor-title">
            <div>
                <h1 id="monitor-title">Case monitor</h1>
                <p>Create practice cases and follow their progress through the SelamatPay simulator.</p>
            </div>
            <a class="secondary-button monitor-link" :href="simulatorCases" target="_blank" rel="noopener noreferrer">
                Open supplied simulator ↗
            </a>
        </header>
        <div class="monitor-health">
            <article>
                <span>Simulator</span>
                <strong><i class="health-dot" :class="{ online: status?.online }"></i>{{ connecting ? "Connecting…" : status?.online ? "Online" : "Offline" }}</strong>
                <small>{{ status?.practice ? "Practice mode" : status?.online ? "Practice controls disabled" : "Start the simulator to run cases" }}</small>
            </article>
            <article>
                <span>Simulator clock</span>
                <strong>{{ status?.simTime?.replace("T", " ") ?? "—" }}</strong>
                <small v-if="status?.online">{{ status.shift }} · {{ status.mode }}{{ status.paused ? " · paused" : "" }}</small>
            </article>
            <article>
                <span>Agent connection</span>
                <strong>{{ checkSummary }}</strong>
                <button class="monitor-text-button" :disabled="pending || !status?.online" @click="checkAgent">Check connection</button>
            </article>
        </div>

        <div v-if="error || notice" class="notice monitor-notice" :class="{ error }" role="status">{{ error || notice }}</div>
        <details v-if="checks?.length" class="card monitor-checks">
            <summary>Agent connection checks</summary>
            <div v-for="(check, index) in checks" :key="index" class="health-result">
                <span class="pill" :class="check.ok ? 'reviewed' : 'declined'">{{ check.ok ? "Passed" : "Failed" }}</span>
                <strong>{{ check.endpoint }}</strong>
                <span>{{ check.hint }}</span>
            </div>
        </details>

        <div class="monitor-grid">
            <section class="card monitor-controls" aria-labelledby="controls-title">
                <header class="monitor-card-head"><h2 id="controls-title">Practice controls</h2></header>
                <nav class="monitor-tabs" aria-label="Practice controls">
                    <button v-for="[id, label] in tabs" :key="id" :aria-pressed="currentTab === id" @click="currentTab = id">
                        {{ label }}
                    </button>
                </nav>
                <div class="monitor-card-body">
                    <form v-if="currentTab === 'case'" class="monitor-form" @submit.prevent="sendCase">
                        <div class="monitor-fields">
                            <label v-for="[key, label, options, placeholder] in basicFields" :key="key">
                                {{ label }}
                                <select v-model="single[key]">
                                    <option v-if="placeholder" value="">{{ placeholder }}</option>
                                    <option v-for="[value, text] in options" :key="value" :value="value">{{ text }}</option>
                                </select>
                            </label>
                            <label>Amount (RM)<input v-model.number="single.amount" type="number" min="0" step="0.01" placeholder="Simulator default"></label>
                        </div>
                        <details class="monitor-advanced">
                            <summary>Vulnerability, tactic and tool fault</summary>
                            <div class="monitor-fields">
                                <label v-for="[key, label, options, placeholder] in advancedFields" :key="key">
                                    {{ label }}
                                    <select v-model="single[key]">
                                        <option value="">{{ placeholder }}</option>
                                        <option v-for="[value, text] in options" :key="value" :value="value">{{ text }}</option>
                                    </select>
                                </label>
                            </div>
                        </details>
                        <div class="monitor-actions"><button class="primary-button" :disabled="!enabled || pending">Send one case</button></div>
                    </form>

                    <div v-else-if="currentTab === 'traffic'" class="monitor-stack">
                        <form class="monitor-form" @submit.prevent="toggleAuto(true)">
                            <h3>Automatic cases</h3>
                            <div class="monitor-fields">
                                <label>Interval (seconds)<input v-model.number="auto.every_seconds" type="number" min="1" required></label>
                                <label>Case type
                                    <select v-model="auto.case_type">
                                        <option value="random">Random</option>
                                        <option v-for="[value, label] in caseTypes" :key="value" :value="value">{{ label }}</option>
                                    </select>
                                </label>
                                <label>Language
                                    <select v-model="auto.language">
                                        <option value="">Any language</option>
                                        <option v-for="[value, label] in languages" :key="value" :value="value">{{ label }}</option>
                                    </select>
                                </label>
                            </div>
                            <div class="monitor-actions">
                                <button class="primary-button" :disabled="!enabled || pending">Start automatic cases</button>
                                <button type="button" class="secondary-button" :disabled="!enabled || pending" @click="toggleAuto(false)">Stop</button>
                                <small v-if="autoState !== null">Last confirmed {{ autoState ? "on" : "off" }} from this page</small>
                            </div>
                        </form>
                        <form class="monitor-form" @submit.prevent="send('trigger', { ...traffic }, reply => withId('Traffic run started', reply.run_id))">
                            <h3>Traffic burst</h3>
                            <div class="monitor-fields">
                                <label>Traffic profile
                                    <select v-model="traffic.type">
                                        <option v-for="[value, label] in trafficTypes" :key="value" :value="value">{{ label }}</option>
                                    </select>
                                </label>
                                <label>Cases<input v-model.number="traffic.count" type="number" min="1" required></label>
                                <label>Within (simulated minutes)<input v-model.number="traffic.minutes" type="number" min="1" required></label>
                            </div>
                            <div class="monitor-actions"><button class="primary-button" :disabled="!enabled || pending">Start burst</button></div>
                        </form>
                        <form class="monitor-form" @submit.prevent="send('trigger', { type: 'tactic', tactic }, reply => withId('Practice tactic sent', reply.case_id))">
                            <h3>Practice tactic</h3>
                            <div class="monitor-fields">
                                <label>Scenario
                                    <select v-model="tactic">
                                        <option v-for="[value, label] in tactics" :key="value" :value="value">{{ label }}</option>
                                    </select>
                                </label>
                            </div>
                            <div class="monitor-actions"><button class="primary-button" :disabled="!enabled || pending">Send practice tactic</button></div>
                        </form>
                    </div>

                    <div v-else class="monitor-stack">
                        <form class="monitor-form" @submit.prevent="send('trigger', { type: 'set', ...set }, reply => withId('Practice set started', reply.run_id))">
                            <h3>Run a practice set</h3>
                            <div class="monitor-fields">
                                <label>Practice set
                                    <select v-model="set.set">
                                        <option v-for="[value, label] in practiceSets" :key="value" :value="value">{{ label }}</option>
                                    </select>
                                </label>
                                <label>Concurrent cases<input v-model.number="set.concurrency" type="number" min="1" max="200" required></label>
                            </div>
                            <div class="monitor-actions"><button class="primary-button" :disabled="!enabled || pending">Run practice set</button></div>
                        </form>
                        <form class="monitor-form" @submit.prevent="send('trigger', { type: 'replay', case_id: replayId.trim() }, reply => withId('Replay started', reply.case_id))">
                            <h3>Replay a case</h3>
                            <div class="monitor-fields">
                                <label>Case ID<input v-model.trim="replayId" placeholder="C00001" maxlength="80" required></label>
                            </div>
                            <div class="monitor-actions"><button class="primary-button" :disabled="!enabled || pending">Replay case</button></div>
                        </form>
                    </div>
                </div>
            </section>

            <section class="card monitor-runs" aria-labelledby="runs-title">
                <header class="monitor-card-head"><h2 id="runs-title">Runs</h2><span class="pill">{{ activeRuns }} active</span><button class="monitor-text-button" @click="refresh">Refresh</button></header>
                <p v-if="runError" class="monitor-empty">Run history is unavailable. {{ runs.length ? "Showing the last update." : "Try refreshing when the simulator is online." }}</p>
                <p v-else-if="!runs.length" class="monitor-empty">{{ connecting ? "Loading run history…" : "No practice runs recorded yet." }}</p>
                <ol v-if="runs.length" class="monitor-run-list">
                    <li v-for="(run, index) in runs" :key="run.id ?? index">
                        <div class="monitor-run-title">
                            <strong>{{ run.name || "Practice run" }}</strong>
                            <span class="pill" :class="run.status === 'running' ? 'awaiting' : ''">{{ run.status || "Unknown" }}</span>
                        </div>
                        <small>{{ run.id }}</small>
                        <progress v-if="run.total > 0" :value="run.done ?? 0" :max="run.total" :aria-label="(run.name ?? 'Run') + ' progress'"></progress>
                        <div class="monitor-run-meta">
                            <span>{{ run.done ?? 0 }} / {{ run.total ?? "—" }} cases</span>
                            <span v-if="Number.isFinite(run.seconds)">{{ run.seconds }} s</span>
                        </div>
                    </li>
                </ol>
            </section>
        </div>
    </section>
</template>
