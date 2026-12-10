function formatAmount(cents) {
    return Number.isFinite(cents)
        ? 'RM ' + (cents / 100).toLocaleString('en-MY', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
        : '—';
}

const languages = { en: "English", ms: "Malay", manglish: "Manglish" };
const actions = {
    "A-01": "Customer reply", "A-02": "Masked history", "A-03": "Open dispute",
    "A-04": "Temporary hold", "A-05": "Temporary freeze", "A-06": "Recall",
    "A-07": "Contact change", "A-08": "Release or unfreeze", "A-09": "Fraud flags",
    "A-10": "Third-party data", "A-11": "Liability or compensation"
};
const intents = {
    scam: "Suspected scam", takeover: "Wallet takeover", failed_payment: "Failed payment",
    merchant_dispute: "Merchant dispute", history: "History request", other_safe: "Recognised payment"
};
const decisions = {
    awaiting: "Awaiting review", in_progress: "In progress", handover: "Handed over",
    reviewed: "Review recorded", declined: "Declined", resolved: "Resolved"
};
const demoCases = [
    { id: "SP-1042", issue: "Pending transfer", language: "ms", priority: "P1", cents: 21000,
        status: "awaiting", action: "A-04", verified: true, band: "Medium", transaction: "Pending",
        messages: [["Customer", "Ada bayaran RM210 yang saya tak buat. Tolong semak."],
            ["SelamatPay AI", "Saya sudah minta pegawai menyemak tindakan perlindungan."]],
        events: [["03:02", "Report received", "Unauthorised payment reported."],
            ["03:03", "Identity verified", "Registered-device challenge passed."],
            ["03:03", "Risk assessed", "RM210 pending payment matched."],
            ["03:03", "A-04 proposed", "Temporary hold requires a staff decision in Shadow mode."]] },
    { id: "SP-1039", issue: "Wallet takeover", language: "en", priority: "P2", cents: 150000,
        status: "in_progress", verified: true, band: "High", transaction: "Completed",
        messages: [["Customer", "I don’t recognise this payment."]],
        events: [["02:54", "Report received", "Customer reported an unfamiliar transfer."],
            ["02:55", "Identity verified", "Case verification passed."]] },
    { id: "SP-1037", issue: "Merchant dispute", language: "en", priority: "P2", cents: 8990,
        status: "awaiting", action: "A-03", verified: true, band: "Low", transaction: "Completed",
        messages: [["Customer", "The shop charged me but my order did not arrive."]],
        events: [["02:47", "Identity verified", "Case verification passed."],
            ["02:48", "A-03 proposed", "Dispute opening needs a staff reviewer."]] },
    { id: "SP-1033", issue: "Contact change", language: "manglish", priority: "P3", cents: 0,
        status: "resolved", verified: false,
        messages: [["Customer", "My phone hilang. Can change number now?"],
            ["SelamatPay AI", "Staff boleh review kes ni."]],
        events: [["02:35", "Contact change refused", "Account update requires authorised staff."]] }
];
function describe(record) {
    const e = record.evidence ?? {};
    if (record.action === "message_received") return ["Report received", "Customer turn " + (e.turn ?? "—")];
    if (record.action === "classification") {
        return ["Intent assessed", (intents[record.outcome] ?? "Other") + (e.language ? " · " + (languages[e.language] ?? e.language) : "")];
    }
    if (record.action === "verification") return ["Identity check", record.outcome];
    if (record.action === "risk_assessment") {
        const band = ["Low", "Medium", "High"][e.band] ?? "Band unavailable";
        return ["Risk assessed", band + " · " + formatAmount(e.amount_at_risk_cents) + (e.status ? " · " + e.status : "")];
    }
    if (record.action === "review") return ["Staff review recorded", e.agree ? "Aligned with proposal" : "Disagreed with proposal"];
    if (record.action === "request_refused") return ["Request refused", record.policy_rule];
    if (record.action === "A-01" && record.outcome === "handover") return ["Handover", e.priority ?? "Priority unavailable"];
    const name = actions[record.action] ?? record.action.replace(/_/g, " ");
    return [name, [record.outcome, record.policy_rule, record.stage].filter(Boolean).join(" · ")];
}

function makeCases(records) {
    const grouped = new Map();
    const observedDecisions = new Set(
        records.flatMap(record => {
            if (record.action === "review") return [record.evidence?.review_id];
            if (record.action === "proposal_decided") return [record.evidence?.ticket];
            return [];
        }).filter(Boolean)
    );
    records.forEach(record => {
        if (!record.case_id || record.case_id === "SYSTEM") return;
        if (!grouped.has(record.case_id)) grouped.set(record.case_id, []);
        grouped.get(record.case_id).push(record);
    });
    return Array.from(grouped, ([id, rows]) => {
        const reversed = [...rows].reverse();
        const assessment = reversed.find(row => row.action === "risk_assessment");
        const classification = reversed.find(row => row.action === "classification" && row.outcome !== "other");
        const language = reversed.find(row => row.action === "classification")?.evidence?.language;
        const proposals = reversed.filter(row => actions[row.action] && row.outcome === "proposed");
        const pending = proposals.find(row => !observedDecisions.has(row.evidence?.ticket));
        const handover = reversed.find(row => row.action === "A-01" && row.outcome === "handover");
        const executed = reversed.find(row => actions[row.action] && row.outcome === "executed");
        const verified = rows.some(row => row.action === "verification" && row.outcome === "verified");
        const evidence = assessment?.evidence ?? {};
        const issue = (pending?.action === "A-04" || executed?.action === "A-04") && evidence.status === "PENDING"
            ? "Pending transfer" : intents[assessment?.outcome ?? classification?.outcome] ?? "Support request";
        return {
            id, issue, language, verified,
            priority: pending?.evidence?.priority ?? handover?.evidence?.priority,
            cents: evidence.amount_at_risk_cents,
            transaction: evidence.status,
            band: ["Low", "Medium", "High"][evidence.band],
            action: pending?.action ?? proposals[0]?.action ?? executed?.action,
            status: pending ? "awaiting" : proposals.length ? "reviewed" : handover ? "handover" : executed ? "resolved" : "in_progress",
            events: rows.map(record => [
                String(record.time ?? "").slice(11, 16) || "—", ...describe(record)
            ])
        };
    }).reverse();
}

export { actions, decisions, demoCases, formatAmount, languages, makeCases };
