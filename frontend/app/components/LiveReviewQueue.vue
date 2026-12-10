<script setup>
import { actions } from "../lib/case-data.js";
import { practiceRequest } from "../lib/practice-api.js";

const props = defineProps({
    token: { type: String, required: true },
    caseFilter: { type: String, default: "" },
    simulatorStaff: { type: String, required: true },
});
const emit = defineEmits(["changed"]);
const state = ref(null);
const localFilter = ref(props.caseFilter);
const selected = ref(null);
const caseInfo = ref(null);
const reviewing = ref(null);
const chosen = ref("");
const note = ref("");
const mode = ref("");
const pending = ref(false);
const error = ref("");
const notice = ref("");
const dialog = ref(null);
const queue = computed(() => state.value?.queue ?? []);
const visible = computed(() => {
    const search = localFilter.value.trim().toLowerCase();
    return queue.value.filter(item => !search || item.caseId?.toLowerCase().includes(search));
});
const manual = computed(() => state.value?.mode === "manual");
const decisionLabels = { approve: "Approve proposal", reject: "Reject proposal", take: "Take case" };
const roleLabels = { customer: "Customer", agent: "SelamatPay agent", human: "Staff reviewer", system: "Simulator" };
const reasonFor = item => item.kind === "proposal" ? actions[item.action] ?? item.action : "Handover";
let controller = new AbortController();

function call(resource, options = {}) {
    return practiceRequest(resource, props.token, { ...options, signal: controller.signal });
}

function assign(result) {
    state.value = result;
    mode.value = result.mode;
}

async function activity(work, { clearNotice = true } = {}) {
    if (pending.value) return;
    const signal = controller.signal;
    pending.value = true;
    error.value = "";
    if (clearNotice) notice.value = "";
    try {
        await work();
    } catch (failure) {
        if (!signal.aborted) error.value = failure.message;
    } finally {
        if (!signal.aborted) pending.value = false;
    }
}

function refresh() {
    return activity(async () => assign(await call("queue")), { clearNotice: false });
}

function changeMode() {
    return activity(async () => {
        assign(await call("mode", { body: { mode: mode.value } }));
        notice.value = "Simulator reviewer mode is " + state.value.mode + ".";
    });
}

function inspect(item) {
    selected.value = item;
    caseInfo.value = null;
    return activity(async () => { caseInfo.value = await call("chat", { id: item.caseId }); }, { clearNotice: false });
}

function confirm(item, decision) {
    reviewing.value = item;
    chosen.value = decision;
    note.value = "";
    dialog.value.showModal();
}

function decide() {
    const selectedItem = reviewing.value;
    const decision = chosen.value;
    if (!selectedItem || !manual.value) return;
    return activity(async () => {
        assign(await call("decide", { body: { id: selectedItem.id, decision, note: note.value } }));
        dialog.value.close();
        if (queue.value.some(item => item.id === selectedItem.id)) {
            notice.value = "The simulator accepted the decision. Refresh the queue to check its final status.";
        } else {
            const result = { approve: "Proposal approved", reject: "Proposal rejected", take: "Handover accepted" };
            notice.value = result[decision] + " · " + selectedItem.caseId;
        }
        emit("changed");
    });
}

watch(() => props.caseFilter, value => { localFilter.value = value; });
onMounted(refresh);
onBeforeUnmount(() => controller.abort());
</script>

<template>
    <section class="subview" aria-labelledby="live-review-title">
        <header class="workspace-section-row workspace-page-head">
            <div><h1 id="live-review-title">Live staff review</h1><p>Decide on proposals or accept handovers from the simulator’s practice queue.</p></div>
            <a class="secondary-button monitor-link" :href="simulatorStaff" target="_blank" rel="noopener noreferrer">Open supplied staff console ↗</a>
        </header>
        <div class="card workspace-audit-health">
            <div>
                <strong>Reviewer mode</strong>
                <small>Manual mode lets you decide. This setting applies to all simulator practice cases.</small>
            </div>
            <form class="live-review-mode" @submit.prevent="changeMode">
                <select v-model="mode" aria-label="Reviewer mode" :disabled="!state || pending">
                    <option disabled value="">Loading…</option>
                    <option value="auto">Automatic</option>
                    <option value="manual">Manual</option>
                </select>
                <button class="secondary-button" :disabled="pending || !state || state.mode === mode">Apply mode</button>
            </form>
        </div>
        <p v-if="error || notice" class="notice monitor-notice" :class="{ error }" role="status">{{ error || notice }}</p>
        <div class="card workspace-review-table">
            <div class="monitor-card-head">
                <h2>Awaiting staff</h2><span class="pill">{{ visible.length }} items</span>
                <button class="monitor-text-button live-queue-refresh" :disabled="pending" @click="refresh">Refresh queue</button>
            </div>
            <div class="workspace-audit-tools monitor-fields">
                <label>Filter by case ID<input v-model="localFilter" type="search" placeholder="e.g. C00001"></label>
            </div>
            <p v-if="!visible.length" class="workspace-empty">
                {{ pending ? "Loading the simulator queue…" : localFilter ? "No pending review items for this case." : "No items are waiting in the simulator queue." }}
            </p>
            <div v-else class="table-wrap">
                <table aria-label="Live review queue">
                    <thead><tr><th scope="col">Case</th><th scope="col">Item</th><th scope="col">Priority</th><th scope="col">Wait</th><th scope="col">Decision</th></tr></thead>
                    <tbody>
                        <tr v-for="item in visible" :key="item.id">
                            <td><button class="case-id" :disabled="pending" @click="inspect(item)">{{ item.caseId }}</button></td>
                            <td class="issue">{{ reasonFor(item) }}<small>{{ item.reason || (item.kind === "proposal" ? "Agent proposal" : "Staff handover") }}</small></td>
                            <td><span class="pill" :class="item.priority?.toLowerCase()">{{ item.priority ?? "—" }}</span></td>
                            <td>{{ item.waitingMinutes ?? "—" }} min</td>
                            <td>
                                <div class="review-actions">
                                    <template v-if="item.kind === 'proposal'">
                                        <button class="secondary-button" :disabled="!manual || pending" @click="confirm(item, 'approve')">Approve</button>
                                        <button class="secondary-button" :disabled="!manual || pending" @click="confirm(item, 'reject')">Reject</button>
                                    </template>
                                    <button v-else class="secondary-button" :disabled="!manual || pending" @click="confirm(item, 'take')">Take case</button>
                                </div>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>
        <section v-if="selected" class="card workspace-chat" aria-label="Case conversation">
            <header class="monitor-card-head"><h2>Case {{ selected.caseId }}</h2><span class="pill">{{ caseInfo?.verified ? "Identity verified" : caseInfo?.status ?? "Loading case" }}</span></header>
            <ol v-if="caseInfo" class="messages workspace-messages">
                <li v-for="(message, index) in caseInfo.transcript" :key="index" :class="{ customer: message.speaker === 'customer' }">
                    <b>{{ roleLabels[message.speaker] ?? message.speaker }}</b><p>{{ message.text }}</p>
                </li>
            </ol>
        </section>
        <dialog ref="dialog" aria-labelledby="decision-title">
            <header class="dialog-head">
                <h2 id="decision-title">{{ decisionLabels[chosen] }}</h2>
                <button type="button" class="icon-button" aria-label="Close" :disabled="pending" @click="dialog.close()">×</button>
            </header>
            <form v-if="reviewing" @submit.prevent="decide">
                <p><strong>{{ reviewing.caseId }} · {{ reasonFor(reviewing) }}</strong></p>
                <p v-if="reviewing.reason">{{ reviewing.reason }}</p>
                <p v-if="reviewing.durationHours">Duration {{ reviewing.durationHours }} hours</p>
                <label for="review-note">Note (optional)</label>
                <input id="review-note" v-model="note" maxlength="500" :disabled="pending">
                <p v-if="error" class="error" role="status">{{ error }}</p>
                <div class="dialog-actions">
                    <button type="button" class="secondary-button" :disabled="pending" @click="dialog.close()">Cancel</button>
                    <button class="primary-button" :disabled="pending">{{ pending ? "Sending…" : "Confirm " + (chosen === 'take' ? 'handover' : chosen === 'approve' ? 'approval' : 'rejection') }}</button>
                </div>
            </form>
        </dialog>
    </section>
</template>
