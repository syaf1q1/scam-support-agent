<script setup>
import { actions, formatAmount, languages } from "../lib/case-data.js";
const props = defineProps({
    cases: { type: Array, required: true },
    live: Boolean,
    simulatorStaff: { type: String, required: true },
});
const emit = defineEmits(["review", "open"]);
const queued = computed(() => props.cases.filter(item => item.status === "awaiting"));
</script>

<template>
    <section class="subview" aria-labelledby="review-queue-title">
        <header class="workspace-section-row workspace-page-head">
            <div>
                <h1 id="review-queue-title">Review queue</h1>
                <p>{{ live ? "Proposals without a decision in the most recent agent audit." : "Sample proposals awaiting a reviewer decision." }}</p>
            </div>
            <a class="secondary-button monitor-link" :href="simulatorStaff" target="_blank" rel="noopener noreferrer">Open simulator staff console ↗</a>
        </header>
        <div class="card workspace-review-table">
            <div class="monitor-card-head"><h2>Awaiting review</h2><span class="pill">{{ queued.length }} proposals</span></div>
            <p v-if="!queued.length" class="workspace-empty">There are no proposals awaiting review in this view.</p>
            <div v-else class="table-wrap">
                <table>
                    <thead><tr><th scope="col">Case</th><th scope="col">Proposal</th><th scope="col">Priority</th><th scope="col">Amount</th><th scope="col">Review</th></tr></thead>
                    <tbody>
                        <tr v-for="item in queued" :key="item.id">
                            <td><button class="case-id" @click="emit('open', item.id)">{{ item.id }}</button></td>
                            <td class="issue">{{ actions[item.action] ?? item.issue }}<small>{{ item.issue }} · {{ languages[item.language] ?? "Language unavailable" }}</small></td>
                            <td><span class="pill" :class="item.priority?.toLowerCase()">{{ item.priority ?? "—" }}</span></td>
                            <td class="amount">{{ formatAmount(item.cents) }}</td>
                            <td><button class="secondary-button" @click="emit('review', item.id)">Review proposal</button></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>
    </section>
</template>
