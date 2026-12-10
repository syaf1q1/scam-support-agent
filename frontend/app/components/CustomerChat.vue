<script setup>
defineProps({ live: Boolean, simulatorChat: { type: String, required: true } });
const emit = defineEmits(["add-case"]);
const scenarios = {
    payment: {
        name: "Pending payment", language: "Malay", code: "ms", message: "Ada bayaran RM210 yang saya tak buat. Tolong semak.",
        welcome: "Saya pembantu AI SelamatPay. Pegawai boleh ambil alih bila-bila masa. Apa yang berlaku?",
        challenge: "Terima kasih. Identiti anda perlu disahkan sebelum saya semak bayaran itu.",
        finish: "Identiti anda sudah disahkan. Saya sudah minta pegawai menyemak permintaan untuk menahan bayaran sementara.",
        issue: "Pending transfer", cents: 21000, priority: "P1", verified: true, band: "Medium", transaction: "Pending", action: "A-04",
    },
    takeover: {
        name: "Wallet takeover", language: "English", code: "en", message: "I don’t recognise this RM330 transfer. Can you check it?",
        welcome: "I’m SelamatPay’s AI assistant. A staff member can take over at any time. How can I help?",
        challenge: "I can help check the payment after confirming your identity.",
        finish: "Your identity is verified. I’m passing this to staff. Their response target is five minutes.",
        issue: "Wallet takeover", cents: 33000, priority: "P1", verified: true, band: "High", transaction: "Completed",
    },
    contact: {
        name: "Contact update", language: "Manglish", code: "manglish", message: "Phone hilang. Can tukar registered number sekarang?",
        welcome: "Hi, saya AI assistant SelamatPay. Staff boleh ambil alih bila-bila masa. Apa yang boleh saya bantu?",
        finish: "Saya tidak boleh tukar nombor itu di sini. Saya serahkan kes ni kepada staff.",
        issue: "Contact change", cents: 0, priority: "P3", verified: false,
    },
};
const scenario = ref("payment");
const phase = ref("report");
const authoring = ref(scenarios.payment.message);
const messages = ref([["SelamatPay AI", scenarios.payment.welcome]]);
const added = ref(false);
const example = computed(() => scenarios[scenario.value]);

function choose(id) {
    scenario.value = id;
    phase.value = "report";
    authoring.value = example.value.message;
    messages.value = [["SelamatPay AI", example.value.welcome]];
    added.value = false;
}
function send() {
    const report = authoring.value.trim();
    if (!report || phase.value !== "report") return;
    messages.value.push(["Customer", report]);
    if (example.value.challenge) {
        messages.value.push(["SelamatPay AI", example.value.challenge]);
        phase.value = "verify";
    } else {
        complete();
    }
}
function complete() {
    messages.value.push(["SelamatPay AI", example.value.finish]);
    phase.value = "done";
}
function add() {
    if (added.value || phase.value !== "done") return;
    const info = example.value;
    const events = [["03:02", "Report received", "Customer report captured in the sample chat."]];
    if (info.verified) events.push(["03:03", "Identity verified", "Sample verification completed."]);
    events.push(["03:03", info.action ? "A-04 proposed" : "Staff handover", info.action
        ? "Temporary hold sent for human review." : "Case referred to staff."]);
    emit("add-case", {
        issue: info.issue, language: info.code, priority: info.priority, cents: info.cents,
        status: info.action ? "awaiting" : "handover", action: info.action, verified: info.verified,
        band: info.band, transaction: info.transaction,
        events, messages: messages.value.map(([speaker, text]) => [speaker, text]),
    });
    added.value = true;
}
</script>

<template>
    <section class="subview" aria-labelledby="chat-title">
        <header class="workspace-section-row workspace-page-head">
            <div><h1 id="chat-title">Customer chat</h1><p>Try a scripted sample conversation and send it to the case register.</p></div>
            <a class="secondary-button monitor-link" :href="simulatorChat" target="_blank" rel="noopener noreferrer">Open simulator chat tester ↗</a>
        </header>
        <div class="workspace-home-grid">
            <section class="card workspace-chat" aria-label="Sample chat">
                <header class="monitor-card-head"><h2>SelamatPay support</h2><span class="pill">{{ example.language }} · Sample</span></header>
                <ol class="messages workspace-messages" aria-live="polite">
                    <li v-for="([speaker, text], index) in messages" :key="index" :class="{ customer: speaker === 'Customer' }">
                        <b>{{ speaker }}</b><p>{{ text }}</p>
                    </li>
                </ol>
                <form v-if="phase === 'report'" class="workspace-composer" @submit.prevent="send">
                    <label for="sample-report">Sample customer report</label>
                    <textarea id="sample-report" v-model="authoring" rows="2" maxlength="450" required></textarea>
                    <button class="primary-button">Send sample report</button>
                </form>
                <div v-else-if="phase === 'verify'" class="workspace-composer">
                    <p>This demo verification uses no account credentials.</p>
                    <button class="primary-button" @click="complete">Complete sample verification</button>
                </div>
                <div v-else class="workspace-composer">
                    <p v-if="added" role="status">Case saved to the sample register.</p>
                    <button v-if="!added" class="primary-button" @click="add">{{ live ? "Add to sample register" : "Open in case register" }}</button>
                    <button class="secondary-button" @click="choose(scenario)">Restart chat</button>
                </div>
            </section>
            <aside class="card workspace-scenarios" aria-labelledby="scenario-title">
                <h2 id="scenario-title">Choose a scenario</h2>
                <button v-for="(option, id) in scenarios" :key="id" :aria-pressed="scenario === id" @click="choose(id)">
                    <span><strong>{{ option.name }}</strong><small>{{ option.language }}</small></span><span aria-hidden="true">→</span>
                </button>
                <h2>Case progress</h2>
                <ol class="workspace-steps">
                    <li><span :class="{ complete: phase !== 'report' }"></span>Report received</li>
                    <li><span :class="{ complete: phase === 'done' }"></span>{{ example.verified ? "Identity checked" : "Restricted request identified" }}</li>
                    <li><span :class="{ complete: phase === 'done' }"></span>Staff review queued</li>
                </ol>
            </aside>
        </div>
    </section>
</template>
