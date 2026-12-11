<script setup>
import { actions, decisions, demoCases, languages } from "./lib/case-data.js";
import { fetchAgentSnapshot } from "./lib/agent-api.js";

const config = useRuntimeConfig();
const simulator = config.public.simulatorBaseUrl.replace(/\/+$/, "");
const simulatorCases = simulator + "/cases";
const simulatorStaff = simulator + "/staff";
const simulatorChat = simulator + "/chat";
const simulatorSetup = simulator + "/setup";
const simulatorAudit = simulator + "/audit";
const views = [
    ["home", "Home"], ["cases", "Cases"], ["monitor", "Case monitor"], ["chat", "Customer chat"],
    ["review", "Review queue"], ["audit", "Audit"], ["operations", "Operations"], ["policy", "Policy"],
];
const navigationViews = views.filter(([id]) => id !== "monitor");
const sampleCases = ref(structuredClone(demoCases));
let nextSampleId = 1050;

function sampleData() {
    const policy = { version: "1.0", rules: { actions: Object.fromEntries(
        Object.entries(actions).map(([id, name]) => [id, { name }]),
    ) } };
    return {
        cases: sampleCases.value,
        records: [],
        policy,
        stages: Object.fromEntries(Object.keys(actions).map(id => [id, { stage: "shadow", cases: 0 }])),
        audit: null,
    };
}

const data = ref(sampleData());
const requestedView = useRequestURL().searchParams.get("view");
const view = ref(views.some(([id]) => id === requestedView) ? requestedView : "home");
const chatSource = ref("sample");
const reviewCaseId = ref("");
const selectedId = ref(data.value.cases[0]?.id ?? "");
const token = ref("");
const tokenInput = ref("");
const error = ref("");
const status = ref("");
const busy = ref(false);
const sourceDialog = ref(null);
const reviewDialog = ref(null);
const revision = ref(0);
let pending = null;

const live = computed(() => Boolean(token.value));
const selectedCase = computed(() => data.value.cases.find(item => item.id === selectedId.value) ?? null);
const awaiting = computed(() => selectedCase.value?.status === "awaiting");
const stageLabel = computed(() => {
    const levels = Object.values(data.value.stages);
    return levels.length && levels.every(info => info.stage === "shadow") ? "Shadow mode" : "Action stages vary";
});
const metrics = computed(() => [
    ["Cases in register", data.value.cases.length],
    ["Urgent cases", data.value.cases.filter(item => item.priority === "P1").length],
    [live.value ? "Proposals without a logged decision" : "Awaiting review",
        data.value.cases.filter(item => item.status === "awaiting").length],
]);
const languageCounts = computed(() => [...Object.entries(languages), ["unknown", "Unspecified"]].map(([code, label]) => ({
    label,
    total: data.value.cases.filter(item => code === "unknown" ? !languages[item.language] : item.language === code).length,
})));

function openView(next) {
    if (!views.some(([id]) => id === next)) return;
    view.value = next;
    const url = new URL(window.location.href);
    if (next === "home") url.searchParams.delete("view");
    else url.searchParams.set("view", next);
    window.history.replaceState(window.history.state, "", url);
}

function navigate(id) {
    if (id === "review") reviewCaseId.value = "";
    openView(id);
}

function openStaff(id = "") {
    reviewCaseId.value = id;
    openView("review");
}

function selectChatSource(source) {
    if (source === "live" && !live.value) {
        showConnection();
        return;
    }
    chatSource.value = source;
}

function openCase(id) {
    revision.value++;
    selectedId.value = id;
    openView("cases");
}

function showReview(id = selectedId.value) {
    if (live.value) {
        openStaff(id);
        return;
    }
    selectedId.value = id;
    reviewDialog.value.showModal();
}

function addSampleCase(details) {
    const item = { id: "SP-DEMO-" + nextSampleId++, ...details };
    sampleCases.value.unshift(item);
    if (!live.value) openCase(item.id);
}

function cancelRequest() {
    pending?.controller.abort();
    pending = null;
    busy.value = false;
}

function showConnection() {
    error.value = "";
    tokenInput.value = "";
    sourceDialog.value.showModal();
}

function closeConnection() {
    tokenInput.value = "";
    if (pending?.connecting) cancelRequest();
}

function useSampleData() {
    cancelRequest();
    token.value = "";
    data.value = sampleData();
    selectedId.value = data.value.cases[0]?.id ?? "";
    status.value = "";
    error.value = "";
    revision.value++;
    sourceDialog.value.close();
}

async function loadLive(secret, connecting) {
    if (!secret) return;
    cancelRequest();
    const controller = new AbortController();
    pending = { controller, connecting };
    busy.value = true;
    error.value = "";
    try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]);
        const snapshot = await fetchAgentSnapshot(secret, signal);
        if (controller.signal.aborted) return;
        data.value = snapshot;
        token.value = secret;
        if (!snapshot.cases.some(item => selectedId.value === item.id)) {
            selectedId.value = snapshot.cases[0]?.id ?? "";
        }
        status.value = snapshot.audit.ok
            ? "Connected. Cases reflect the latest audit snapshot."
            : "Connected. The backend reported an audit verification failure.";
        if (connecting) {
            revision.value++;
            sourceDialog.value.close();
        }
    } catch (failure) {
        if (!controller.signal.aborted) {
            error.value = failure?.message ?? "The connection failed.";
            if (!connecting) status.value = "Refresh failed. The last loaded audit snapshot is still displayed.";
        }
    } finally {
        if (pending?.controller === controller) {
            pending = null;
            busy.value = false;
        }
    }
}

function sampleDecision(statusCode) {
    const item = selectedCase.value;
    if (!item || live.value || !awaiting.value) return;
    item.status = statusCode;
    item.events.push(["03:04", statusCode === "reviewed" ? "Sample approval" : "Sample decline", "Decision recorded in this tab."]);
    reviewDialog.value.close();
}

watch(live, connected => {
    chatSource.value = connected ? "live" : "sample";
    if (!connected) reviewCaseId.value = "";
});
onBeforeUnmount(cancelRequest);
</script>

<template>
    <header class="masthead">
        <a class="brand" href="/" aria-label="SelamatPay Home" @click.prevent="openView('home')">
            <svg viewBox="0 0 32 36" aria-hidden="true">
                <path d="M16 1c4 3 10 4 15 5v10c0 9-5 14-15 19C6 30 1 25 1 16V6c5-1 11-2 15-5Z" fill="currentColor"/>
                <path d="m8 17 5 5 10-11" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            SelamatPay
        </a>
        <nav class="nav" aria-label="Workspace">
            <button v-for="[id, label] in navigationViews" :key="id" :aria-current="view === id ? 'page' : undefined" @click="navigate(id)">
                {{ label }}
            </button>
        </nav>
        <button v-if="view !== 'monitor'" class="source" :class="{ live }" @click="showConnection">
            <span aria-hidden="true"></span>{{ live ? "Live audit" : "Sample data" }}
        </button>
        <span v-else class="source monitor-source">Local simulator</span>
    </header>

    <main>
        <section v-if="status" class="notice" :class="{ error: error || data.audit?.ok === false }" role="status">
            {{ status }}
        </section>
        <WorkspaceHome v-if="view === 'home'" :live="live" :simulator-setup="simulatorSetup"
            @open="openView" @connect="showConnection" />
        <div v-show="view === 'cases'" class="register">
            <CaseRegister :key="revision" :cases="data.cases" :selected-id="selectedId" :live="live" :busy="busy"
                @select="selectedId = $event" @refresh="loadLive(token, false)" />
            <CaseInspector :key="selectedId" :selected-case="selectedCase" :live="live" :simulator-cases="simulatorCases"
                @review="showReview()" />
        </div>

        <CaseMonitor v-if="view === 'monitor'" :simulator-cases="simulatorCases" />
        <nav v-if="view === 'chat'" class="chat-switch" aria-label="Chat data source">
            <button class="secondary-button" :aria-pressed="chatSource === 'sample'" @click="selectChatSource('sample')">Sample chat</button>
            <button class="secondary-button" :aria-pressed="chatSource === 'live'" @click="selectChatSource('live')">Live practice</button>
        </nav>
        <CustomerChat v-show="view === 'chat' && chatSource === 'sample'" :live="live" :simulator-chat="simulatorChat" @add-case="addSampleCase" />
        <LiveCustomerChat v-if="live" v-show="view === 'chat' && chatSource === 'live'" :token="token" @staff="openStaff" />
        <LiveReviewQueue v-if="view === 'review' && live" :token="token" :case-filter="reviewCaseId"
            :simulator-staff="simulatorStaff" @changed="loadLive(token, false)" />
        <ReviewQueue v-else-if="view === 'review'" :cases="data.cases" :simulator-staff="simulatorStaff"
            @open="openCase" @review="showReview" />
        <AuditExplorer v-if="view === 'audit'" :cases="data.cases" :records="data.records" :audit="data.audit"
            :live="live" :busy="busy" :simulator-audit="simulatorAudit"
            @open="openCase" @refresh="loadLive(token, false)" @connect="showConnection" />

        <section v-if="view === 'operations'" class="subview" aria-label="Operations overview">
            <h1>Operations</h1>
            <p>{{ live ? "Counts use the authenticated audit snapshot." : "Counts reflect the sample cases in this tab." }}</p>
            <div class="metrics">
                <div v-for="[label, count] in metrics" :key="label" class="card metric"><span>{{ label }}</span><strong>{{ count }}</strong></div>
            </div>
            <section class="card">
                <h2>Cases by language</h2>
                <div v-for="{ label, total } in languageCounts" :key="label" class="chart-row">
                    <span>{{ label }}</span><progress :max="Math.max(data.cases.length, 1)" :value="total" :aria-label="label + ' case count'"></progress><b>{{ total }}</b>
                </div>
            </section>
            <section class="card">
                <h2>Audit integrity</h2>
                <p class="description">
                    {{ data.audit ? (data.audit.ok ? "Audit chain verified" : "Audit verification reported a failure") : "Connect live to run the agent’s audit check." }}
                </p>
            </section>
        </section>

        <section v-if="view === 'policy'" class="subview" aria-label="Policy and action stages">
            <h1>Policy &amp; stages</h1>
            <p>Annex A · Policy v{{ data.policy.version }}<span v-if="data.policy.approved_by"> · {{ data.policy.approved_by }}</span></p>
            <div class="card table-wrap">
                <table class="policy-table">
                    <thead><tr><th>Action ID</th><th>Action</th><th>Stage</th><th>Reviewed</th><th>Agreement</th></tr></thead>
                    <tbody>
                        <tr v-for="(info, id) in data.stages" :key="id">
                            <td><b>{{ id }}</b></td>
                            <td>{{ data.policy.rules?.actions?.[id]?.name ?? actions[id] }}</td>
                            <td><span class="pill">{{ info.stage }}</span></td>
                            <td>{{ info.cases ?? "—" }}</td>
                            <td>{{ Number.isFinite(info.agreement) ? Math.round(info.agreement * 100) + "%" : "—" }}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>
    </main>

    <footer class="footer">
        <span>Policy v{{ data.policy.version }} · {{ stageLabel }}</span>
        <span>{{ live ? "Local simulator · Authenticated audit" : "Fictional wallet simulator" }}</span>
    </footer>

    <dialog ref="sourceDialog" aria-labelledby="connection-title" @close="closeConnection">
        <header class="dialog-head">
            <h2 id="connection-title">Data source</h2>
            <button class="icon-button" aria-label="Close" @click="sourceDialog.close()">×</button>
        </header>
        <form @submit.prevent="loadLive(tokenInput.trim(), true)">
            <p>Connect using the local backend’s simulator token. The token stays in this tab until you refresh or switch to sample data.</p>
            <label for="token">Simulator token</label>
            <input id="token" v-model="tokenInput" type="password" autocomplete="off" spellcheck="false" required>
            <p v-if="error" class="error" role="status">{{ error }}</p>
            <div class="dialog-actions">
                <button type="button" class="secondary-button" @click="useSampleData">Use sample data</button>
                <button type="submit" class="primary-button" :disabled="busy">{{ busy ? "Connecting…" : "Connect live" }}</button>
            </div>
        </form>
    </dialog>
    <dialog ref="reviewDialog" aria-labelledby="review-title">
        <header class="dialog-head">
            <h2 id="review-title">{{ awaiting ? "Review proposal" : "Review case" }}</h2>
            <button class="icon-button" aria-label="Close" @click="reviewDialog.close()">×</button>
        </header>
        <div v-if="selectedCase" class="dialog-body">
            <p><strong>{{ selectedCase.id }} · {{ actions[selectedCase.action] ?? selectedCase.issue }}</strong></p>
            <template v-if="awaiting">
                <p>Try a reviewer decision on this sample case. It updates this tab and the sample audit timeline.</p>
                <div class="dialog-actions">
                    <button class="secondary-button" @click="sampleDecision('declined')">Sample decline</button>
                    <button class="primary-button" @click="sampleDecision('reviewed')">Sample approval</button>
                </div>
            </template>
            <p v-else>{{ decisions[selectedCase.status] }}. Open the audit trail for the case history.</p>
        </div>
    </dialog>
</template>
