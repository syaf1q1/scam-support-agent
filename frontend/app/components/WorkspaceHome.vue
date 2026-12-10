<script setup>
defineProps({ live: Boolean, simulatorSetup: { type: String, required: true } });
const emit = defineEmits(["open", "connect"]);
const server = ref(null);
const history = ref(null);
const loading = ref(true);
let controller;

const shortcuts = [
    ["chat", "Customer chat", "Try a guided sample conversation."],
    ["review", "Review queue", "Inspect proposed actions and open staff review."],
    ["audit", "Audit explorer", "Trace verification, decisions and handovers."],
    ["operations", "Operations", "Follow case counts and audit integrity."],
];
const latest = computed(() => history.value?.slice(0, 3) ?? []);

async function refresh() {
    controller?.abort();
    const attempt = new AbortController();
    controller = attempt;
    loading.value = true;
    const options = { cache: "no-store", signal: AbortSignal.any([attempt.signal, AbortSignal.timeout(13000)]) };
    const outcomes = await Promise.allSettled(["status", "runs"].map(async key => {
        const response = await fetch("/api/simulator/" + key, options);
        if (!response.ok) throw new Error("Simulator status unavailable");
        return response.json();
    }));
    if (attempt.signal.aborted) return;
    server.value = outcomes[0].status === "fulfilled" ? outcomes[0].value : null;
    history.value = outcomes[1].status === "fulfilled" ? outcomes[1].value.runs : null;
    loading.value = false;
}
onMounted(refresh);
onBeforeUnmount(() => controller?.abort());
</script>

<template>
    <section class="subview workspace-home" aria-labelledby="home-title">
        <header class="workspace-hero">
            <div class="workspace-hero-copy">
                <h1 id="home-title">SelamatPay<br>workspace</h1>
                <p>Run practice cases, review protective actions, and follow each decision through the audit trail.</p>
                <div class="workspace-actions">
                    <button class="workspace-hero-button" @click="emit('open', 'monitor')">Open case monitor <span aria-hidden="true">→</span></button>
                    <button class="workspace-hero-secondary" @click="emit('open', 'cases')">Browse cases</button>
                </div>
            </div>
            <div class="workspace-status" aria-label="Connection status">
                <div class="workspace-status-title"><h2>Connections</h2><button :disabled="loading" @click="refresh">Refresh</button></div>
                <dl>
                    <div><dt>Simulator</dt><dd><span class="health-dot" :class="{ online: server?.online }"></span>{{ loading ? "Checking…" : server?.online ? "Online" : "Offline" }}</dd></div>
                    <div><dt>Practice mode</dt><dd>{{ server?.online ? (server.practice ? "Enabled" : "Disabled") : "—" }}</dd></div>
                    <div><dt>Agent audit</dt><dd>{{ live ? "Live data" : "Sample data" }}</dd></div>
                </dl>
                <div class="workspace-links">
                    <button v-if="!live" class="workspace-connect" @click="emit('connect')">Connect agent audit <span aria-hidden="true">→</span></button>
                    <a class="workspace-connect" :href="simulatorSetup" target="_blank" rel="noopener noreferrer">Simulator setup ↗</a>
                </div>
            </div>
        </header>
        <div class="workspace-home-grid">
            <section aria-labelledby="workspace-tools">
                <h2 id="workspace-tools" class="section-heading">Workspace tools</h2>
                <div class="workspace-tools">
                    <button v-for="[key, name, description] in shortcuts" :key="key" class="card workspace-tool" @click="emit('open', key)">
                        <span class="workspace-tool-head"><span class="workspace-tool-icon" aria-hidden="true">
                            <svg v-if="key === 'chat'" viewBox="0 0 24 24"><path d="M4 5h16v11H10l-6 4zM8 9h8m-8 3h6"/></svg>
                            <svg v-else-if="key === 'review'" viewBox="0 0 24 24"><path d="M12 22s7-4 7-10V5l-7-3-7 3v7c0 6 7 10 7 10Z"/><path d="m9 12 2 2 4-4"/></svg>
                            <svg v-else-if="key === 'audit'" viewBox="0 0 24 24"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7m-7 4h7"/></svg>
                            <svg v-else viewBox="0 0 24 24"><path d="M4 4v16h16M8 16v-4m4 4V7m4 9V9"/></svg>
                        </span><span aria-hidden="true">↗</span></span>
                        <strong>{{ name }}</strong><small>{{ description }}</small>
                    </button>
                </div>
            </section>
            <section aria-labelledby="workspace-recent">
                <div class="workspace-section-row">
                    <h2 id="workspace-recent" class="section-heading">Recent practice runs</h2>
                    <button class="monitor-text-button" @click="emit('open', 'monitor')">View runs</button>
                </div>
                <div class="card workspace-runs">
                    <p v-if="!latest.length" class="description">
                        {{ loading ? "Loading runs…" : history ? "No practice runs recorded yet." : "Simulator run history is unavailable." }}
                    </p>
                    <div v-for="(run, index) in latest" :key="run.id ?? index" class="workspace-run">
                        <div><strong>{{ run.name || "Practice run" }}</strong><small>{{ run.done ?? 0 }} / {{ run.total ?? "—" }} cases</small></div>
                        <span class="pill" :class="{ awaiting: run.status === 'running' }">{{ run.status || "Unknown" }}</span>
                    </div>
                </div>
            </section>
        </div>
    </section>
</template>
