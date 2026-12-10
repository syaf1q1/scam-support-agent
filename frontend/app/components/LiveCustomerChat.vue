<script setup>
import { caseTypes, languages } from "#shared/practice-options.js";
import { practiceRequest } from "../lib/practice-api.js";

const props = defineProps({ token: { type: String, required: true } });
const emit = defineEmits(["staff"]);
const caseType = ref("victim_pending");
const language = ref("en");
const id = ref("");
const snapshot = ref(null);
const draft = ref("");
const suggested = ref("");
const busy = ref(false);
const error = ref("");
const conversation = ref(null);
const labels = { customer: "Customer", agent: "SelamatPay agent", human: "Staff reviewer", system: "Simulator" };
const closed = computed(() => Boolean(snapshot.value?.endReason) ||
    ["ended", "closed", "done", "finished"].includes(snapshot.value?.status));
let controller = new AbortController();

function call(resource, options = {}) {
    return practiceRequest(resource, props.token, { ...options, signal: controller.signal });
}

async function activity(work) {
    if (busy.value) return;
    const signal = controller.signal;
    busy.value = true;
    error.value = "";
    try {
        await work();
    } catch (failure) {
        if (!signal.aborted) error.value = failure.message;
    } finally {
        if (!signal.aborted) busy.value = false;
    }
}

async function refresh() {
    if (!id.value) return;
    snapshot.value = await call("chat", { id: id.value });
    await nextTick();
    const scroll = conversation.value;
    if (scroll) scroll.scrollTop = scroll.scrollHeight;
}

function acceptSuggestion(reply) {
    suggested.value = reply.suggested;
    draft.value = reply.suggested;
}

function start() {
    void activity(async () => {
        const reply = await call("start", { body: { caseType: caseType.value, language: language.value } });
        id.value = reply.caseId;
        snapshot.value = null;
        acceptSuggestion(reply);
        await refresh();
    });
}

function send() {
    const text = draft.value.trim();
    if (!text || closed.value) return;
    void activity(async () => {
        const reply = await call("say", { body: { id: id.value, text } });
        acceptSuggestion(reply);
        await refresh();
    });
}

function end() {
    void activity(async () => {
        await call("end", { body: { id: id.value } });
        draft.value = "";
        suggested.value = "";
        await refresh();
    });
}

watch(() => props.token, () => {
    controller.abort();
    controller = new AbortController();
    id.value = "";
    snapshot.value = null;
    draft.value = "";
    suggested.value = "";
    busy.value = false;
    error.value = "";
});
onBeforeUnmount(() => controller.abort());
</script>

<template>
    <section class="subview live-chat-view" aria-labelledby="live-chat-title">
        <header class="workspace-section-row workspace-page-head">
            <div><h1 id="live-chat-title">Live customer chat</h1><p>Send practice messages to your running SelamatPay agent.</p></div>
            <button class="secondary-button" @click="emit('staff', id)">Open staff review ↗</button>
        </header>
        <p v-if="error" class="notice error monitor-notice" role="status">{{ error }} <template v-if="id">Refresh the chat to check its current state.</template></p>
        <div class="workspace-home-grid">
            <section class="card workspace-chat" aria-label="Live simulator chat">
                <header class="monitor-card-head">
                    <h2>{{ id ? "Case " + id : "Practice conversation" }}</h2>
                    <span class="pill" :class="{ reviewed: snapshot?.verified }">{{ snapshot?.status ?? "Live simulator" }}</span>
                </header>
                <div v-if="!id || closed" class="workspace-composer">
                    <form class="live-chat-setup" @submit.prevent="start">
                        <div class="monitor-fields">
                            <label>Case type
                                <select v-model="caseType">
                                    <option v-for="[value, label] in caseTypes" :key="value" :value="value">{{ label }}</option>
                                </select>
                            </label>
                            <label>Language
                                <select v-model="language">
                                    <option v-for="[value, label] in languages" :key="value" :value="value">{{ label }}</option>
                                </select>
                            </label>
                        </div>
                        <button class="primary-button" :disabled="busy">{{ id ? "Start another case" : "Start live case" }}</button>
                    </form>
                </div>
                <ol v-if="id" ref="conversation" class="messages workspace-messages" aria-live="polite">
                    <li v-for="(message, index) in snapshot?.transcript ?? []" :key="index" :class="{ customer: message.speaker === 'customer' }">
                        <b>{{ labels[message.speaker] ?? message.speaker }}</b><p>{{ message.text }}</p>
                    </li>
                    <li v-if="!snapshot?.transcript?.length && !closed" class="description">Send the simulator’s suggested opening to begin the conversation.</li>
                </ol>
                <form v-if="id && !closed" class="workspace-composer" @submit.prevent="send">
                    <label for="live-report">Customer message</label>
                    <textarea id="live-report" v-model="draft" rows="3" maxlength="10000" :disabled="busy" required></textarea>
                    <button class="primary-button" :disabled="busy || !draft.trim()">{{ busy ? "Waiting for simulator…" : "Send message" }}</button>
                    <button type="button" class="secondary-button" :disabled="busy || !suggested" @click="draft = suggested">Use simulator reply</button>
                    <button type="button" class="secondary-button" :disabled="busy" @click="end">End chat</button>
                </form>
            </section>
            <aside class="card live-chat-side" aria-labelledby="live-case-title">
                <h2 id="live-case-title">Case details</h2>
                <p v-if="!id" class="description">Start with a fictional case. The simulator supplies the customer replies and sample verification answers.</p>
                <template v-else>
                    <dl class="inspector-facts">
                        <div><dt>Case ID</dt><dd>{{ id }}</dd></div>
                        <div><dt>Identity</dt><dd>{{ snapshot?.verified ? "Verified" : "Awaiting verification" }}</dd></div>
                        <div><dt>Wallet</dt><dd>{{ snapshot?.walletStatus ?? "—" }}</dd></div>
                        <div><dt>Simulator time</dt><dd>{{ snapshot?.simTime?.replace("T", " ") ?? "—" }}</dd></div>
                        <div v-if="snapshot?.endReason"><dt>Outcome</dt><dd>{{ snapshot.endReason }}</dd></div>
                    </dl>
                    <div class="monitor-actions">
                        <button class="primary-button" @click="emit('staff', id)">Review this case</button>
                        <button class="secondary-button" :disabled="busy" @click="activity(refresh)">Refresh chat</button>
                    </div>
                </template>
            </aside>
        </div>
    </section>
</template>
