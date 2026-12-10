<script setup>
import { decisions, formatAmount, languages } from "../lib/case-data.js";

const props = defineProps({
    cases: { type: Array, required: true },
    selectedId: { type: String, default: "" },
    live: Boolean,
    busy: Boolean,
});
const emit = defineEmits(["select", "refresh"]);
const filters = [["all", "All cases"], ["urgent", "Urgent"], ["review", "Awaiting review"]];
const pageSize = 20;
const filter = ref("all");
const query = ref("");
const page = ref(0);
const visible = computed(() => {
    const search = query.value.trim().toLowerCase();
    return props.cases.filter(item => {
        const matchesFilter = filter.value === "all" ||
            filter.value === "urgent" && item.priority === "P1" ||
            filter.value === "review" && item.status === "awaiting";
        const text = [item.id, item.issue, item.priority, languages[item.language]].join(" ").toLowerCase();
        return matchesFilter && text.includes(search);
    });
});
const pageCount = computed(() => Math.max(1, Math.ceil(visible.value.length / pageSize)));
const pageRows = computed(() => visible.value.slice(page.value * pageSize, (page.value + 1) * pageSize));
const countText = computed(() => {
    if (!pageRows.value.length) return "0 cases";
    const start = page.value * pageSize;
    return (start + 1) + "–" + (start + pageRows.value.length) + " of " + visible.value.length + " cases";
});

watch([filter, query], () => { page.value = 0; });
watch(pageCount, count => { page.value = Math.min(page.value, count - 1); });
</script>

<template>
    <section class="queue" aria-labelledby="register-heading">
        <header class="queue-head">
            <div class="heading-row">
                <h1 id="register-heading">Case register</h1>
                <button v-if="live" class="secondary-button" :disabled="busy" @click="emit('refresh')">Refresh</button>
            </div>
            <div class="toolbar">
                <div class="filters" aria-label="Filter cases">
                    <button v-for="[id, label] in filters" :key="id" :aria-pressed="filter === id" @click="filter = id">
                        {{ label }}
                    </button>
                </div>
                <label class="search">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>
                    <input v-model="query" type="search" placeholder="Search cases" aria-label="Search cases" autocomplete="off">
                </label>
            </div>
        </header>
        <div class="table-wrap">
            <table aria-label="Fraud cases">
                <thead>
                    <tr><th scope="col">Case</th><th scope="col">Issue</th><th scope="col">Priority</th><th scope="col">Amount</th><th scope="col">Status</th></tr>
                </thead>
                <tbody>
                    <tr v-for="item in pageRows" :key="item.id" class="case-row"
                        :class="{ selected: item.id === selectedId }" @click="emit('select', item.id)">
                        <td>
                            <button class="case-id" :aria-pressed="item.id === selectedId" @click.stop="emit('select', item.id)">
                                {{ item.id }}
                            </button>
                        </td>
                        <td class="issue">{{ item.issue }}<small>{{ languages[item.language] ?? "Language unavailable" }}</small></td>
                        <td><span class="pill" :class="item.priority?.toLowerCase()">{{ item.priority ?? "—" }}</span></td>
                        <td class="amount">{{ formatAmount(item.cents) }}</td>
                        <td><span class="pill" :class="item.status">{{ decisions[item.status] }}</span></td>
                    </tr>
                    <tr v-if="!pageRows.length">
                        <td colspan="5" class="empty-row">
                            {{ cases.length ? "No cases match this search." : "No audit cases yet. Run a case in the simulator, then refresh." }}
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
        <div class="results">
            <span>{{ countText }}</span>
            <div v-if="pageCount > 1" class="pagination">
                <button class="secondary-button" :disabled="page === 0" @click="page--">Previous</button>
                <button class="secondary-button" :disabled="page + 1 >= pageCount" @click="page++">Next</button>
            </div>
        </div>
    </section>
</template>
