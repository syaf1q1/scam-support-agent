<script setup>
import { actions, decisions, formatAmount } from "../lib/case-data.js";

const props = defineProps({
    selectedCase: { type: Object, default: null },
    live: Boolean,
    simulatorCases: { type: String, required: true },
});
const emit = defineEmits(["review"]);
const tabs = [["summary", "Summary"], ["audit", "Audit trail"], ["conversation", "Conversation"]];
const tab = ref("summary");
const step = ref(0);
const awaiting = computed(() => props.selectedCase?.status === "awaiting");
const events = computed(() => props.selectedCase?.events ?? []);
const checklist = computed(() => {
    const item = props.selectedCase;
    if (!item) return [];
    const action = actions[item.action];
    const items = [
        [action ? action + (awaiting.value ? " proposed" : "") : decisions[item.status], Boolean(action)],
        [item.verified ? "Identity verified" : "Identity verification unavailable", item.verified],
        [awaiting.value ? "Human approval required" : decisions[item.status], awaiting.value],
    ];
    return items.filter(([label], index) => items.findIndex(entry => entry[0] === label) === index);
});
const facts = computed(() => {
    const item = props.selectedCase;
    if (!item) return [];
    return [["Amount at risk", formatAmount(item.cents)], ["Risk band", item.band ?? "—"], ["Payment status", item.transaction ?? "—"]];
});

function openTab(value) {
    tab.value = value;
    step.value = 0;
}
watch(() => events.value.length, count => { step.value = Math.min(step.value, count); });
</script>

<template>
    <aside class="inspector" aria-label="Selected case">
        <header class="inspector-head">
            <h2>{{ selectedCase ? "Case " + selectedCase.id : "Case review" }}</h2>
            <p v-if="selectedCase">{{ selectedCase.issue }}</p>
        </header>
        <template v-if="selectedCase">
            <nav class="inspector-tabs" aria-label="Case details">
                <button v-for="[id, label] in tabs" :key="id" :aria-pressed="tab === id" @click="openTab(id)">{{ label }}</button>
            </nav>
            <div class="inspector-content">
                <template v-if="tab === 'summary'">
                    <ul class="checklist">
                        <li v-for="[label, confirmed] in checklist" :key="label">
                            <span class="check-icon" :class="{ quiet: !confirmed }" aria-hidden="true">
                                <svg viewBox="0 0 24 24"><path :d="confirmed ? 'm5 12 4 4 10-10' : 'M6 12h12'"/></svg>
                            </span>
                            {{ label }}
                        </li>
                    </ul>
                    <dl class="inspector-facts">
                        <div v-for="[label, value] in facts" :key="label"><dt>{{ label }}</dt><dd>{{ value }}</dd></div>
                    </dl>
                    <button class="primary-button" @click="emit('review')">{{ awaiting ? "Review proposal" : "Review case" }}</button>
                </template>
                <template v-else-if="tab === 'audit'">
                    <div class="audit-tools">
                        <p>{{ step ? "Event " + step + " of " + events.length : events.length + " recorded events" }}</p>
                        <div class="audit-controls">
                            <template v-if="step">
                                <button class="secondary-button" :disabled="step === 1" @click="step--">Back</button>
                                <button class="secondary-button" :disabled="step === events.length" @click="step++">Next</button>
                                <button class="secondary-button" @click="step = 0">Show all</button>
                            </template>
                            <button v-else class="secondary-button" :disabled="!events.length" @click="step = 1">Replay</button>
                        </div>
                    </div>
                    <ol class="timeline">
                        <li v-for="([time, title, text], index) in events.slice(0, step || events.length)" :key="index" :class="{ current: step === index + 1 }">
                            <time>{{ time }}</time> <strong>{{ title }}</strong><p>{{ text }}</p>
                        </li>
                    </ol>
                </template>
                <template v-else-if="live">
                    <p class="description">The live audit contains decision metadata. Use the simulator case monitor for the customer transcript.</p>
                    <p class="description"><a :href="simulatorCases" target="_blank" rel="noopener noreferrer">Open simulator case monitor</a></p>
                </template>
                <ul v-else class="messages">
                    <li v-for="([speaker, text], index) in selectedCase.messages" :key="index"><b>{{ speaker }}</b><p>{{ text }}</p></li>
                </ul>
            </div>
        </template>
        <div v-else class="inspector-content">
            <p class="description">Select a case to see its evidence and audit timeline.</p>
        </div>
    </aside>
</template>
