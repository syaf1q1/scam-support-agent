<script setup>
const props = defineProps({
    cases: { type: Array, required: true },
    records: { type: Array, required: true },
    audit: { type: Object, default: null },
    live: Boolean,
    busy: Boolean,
    simulatorAudit: { type: String, required: true },
});
const emit = defineEmits(["open", "refresh", "connect"]);
const caseId = ref("");
const query = ref("");
const limit = ref(20);

const events = computed(() => {
    if (props.live) return [...props.records].reverse().map((record, index) => ({
        key: record.hash ?? index, caseId: record.case_id, time: record.time, title: record.action, outcome: record.outcome,
        actor: record.actor, rule: record.policy_rule, version: record.policy_version, stage: record.stage, hash: record.hash,
    }));
    return props.cases.flatMap(item => [...item.events].reverse().map(([time, title, summary], index) => ({
        key: item.id + "-" + index, caseId: item.id, time, title, outcome: summary, actor: "Sample",
    })));
});
const allCases = computed(() => [...new Set(events.value.map(event => event.caseId).filter(Boolean))]);
const filtered = computed(() => {
    const text = query.value.trim().toLowerCase();
    return events.value.filter(event => (!caseId.value || event.caseId === caseId.value) &&
        [event.caseId, event.title, event.outcome, event.actor, event.rule].join(" ").toLowerCase().includes(text));
});
const detailsText = value => value || "—";

watch([caseId, query, () => props.live], () => { limit.value = 20; });
watch(() => props.live, () => { caseId.value = ""; query.value = ""; });
</script>

<template>
    <section class="subview" aria-labelledby="audit-title">
        <header class="workspace-section-row workspace-page-head">
            <div><h1 id="audit-title">Audit explorer</h1><p>Find a case event and inspect the rule, outcome, and policy version.</p></div>
            <a class="secondary-button monitor-link" :href="simulatorAudit" target="_blank" rel="noopener noreferrer">Open simulator audit ↗</a>
        </header>
        <div class="card workspace-audit-health">
            <div>
                <strong>{{ !live ? "Sample audit" : audit?.ok ? "Audit chain verified" : "Audit verification reported a failure" }}</strong>
                <small>{{ live ? "Status from the authenticated agent snapshot" : "Connect live to check the agent’s audit chain" }}</small>
            </div>
            <button v-if="live" class="secondary-button" :disabled="busy" @click="emit('refresh')">Refresh audit</button>
            <button v-else class="secondary-button" @click="emit('connect')">Connect agent audit</button>
        </div>
        <div class="card workspace-review-table">
            <div class="workspace-audit-tools monitor-fields">
                <label>Case ID
                    <select v-model="caseId"><option value="">All cases</option><option v-for="id in allCases" :key="id">{{ id }}</option></select>
                </label>
                <label>Search audit<input v-model="query" type="search" placeholder="Action, outcome, or rule"></label>
            </div>
            <p v-if="!filtered.length" class="workspace-empty">No matching audit events.</p>
            <div v-else class="table-wrap">
                <table aria-label="Audit events">
                    <thead><tr><th scope="col">Case</th><th scope="col">Time</th><th scope="col">Event</th><th scope="col">Actor</th><th scope="col">Details</th></tr></thead>
                    <tbody>
                        <tr v-for="event in filtered.slice(0, limit)" :key="event.key">
                            <td>
                                <button v-if="cases.some(item => item.id === event.caseId)" class="case-id" @click="emit('open', event.caseId)">{{ event.caseId }}</button>
                                <span v-else>{{ detailsText(event.caseId) }}</span>
                            </td>
                            <td><time>{{ detailsText(event.time) }}</time></td>
                            <td class="issue">{{ detailsText(event.title) }}<small>{{ detailsText(event.outcome) }}</small></td>
                            <td>{{ detailsText(event.actor) }}</td>
                            <td>
                                <details v-if="live" class="audit-detail">
                                    <summary>Record details</summary>
                                    <dl>
                                        <div><dt>Rule</dt><dd>{{ detailsText(event.rule) }}</dd></div>
                                        <div><dt>Policy version</dt><dd>{{ detailsText(event.version) }}</dd></div>
                                        <div><dt>Stage</dt><dd>{{ detailsText(event.stage) }}</dd></div>
                                        <div><dt>Record hash</dt><dd><code>{{ detailsText(event.hash) }}</code></dd></div>
                                    </dl>
                                </details>
                                <span v-else>Sample</span>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>
            <div class="results">
                <span>{{ Math.min(limit, filtered.length) }} of {{ filtered.length }} events</span>
                <button v-if="filtered.length > limit" class="secondary-button" @click="limit += 20">Show more</button>
            </div>
        </div>
    </section>
</template>
