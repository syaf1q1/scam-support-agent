import { caseTypes, languages } from "#shared/practice-options.js";
import { enforceLocalOrigin, simulatorOrigin, simulatorRequest } from "../../utils/simulator-practice.js";

const getResources = new Set(["chat", "queue"]);
const postResources = new Set(["start", "say", "end", "mode", "decide"]);
const allowedDecisions = { proposal: new Set(["approve", "reject"]), handover: new Set(["take"]) };

function fail(statusCode, statusMessage) {
    throw createError({ statusCode, statusMessage });
}

function identifier(value, label) {
    if (typeof value !== "string" || !/^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$/.test(value)) {
        fail(400, "Invalid " + label);
    }
    return value;
}

function option(value, choices, label) {
    if (!choices.some(([id]) => id === value)) fail(400, "Invalid " + label);
    return value;
}

function textField(value, max, label, { optional = false } = {}) {
    if (optional && value === undefined) return "";
    if (typeof value !== "string" || value.length > max || (!optional && !value.trim())) {
        fail(400, "Invalid " + label);
    }
    return value.trim();
}

async function verifyAgentAccess(event, config) {
    const token = getRequestHeader(event, "x-sim-token");
    if (!token) fail(401, "Simulator token required");
    let response;
    try {
        const prefix = config.agentBaseUrl.replace(/\/+$/, "") + "/";
        response = await fetch(new URL("policy", prefix), {
            headers: { "X-Sim-Token": token, Accept: "application/json" },
            redirect: "error",
            signal: AbortSignal.timeout(5000),
        });
    } catch {
        fail(502, "The local agent is unreachable");
    }
    if (response.status === 401 || response.status === 403) fail(401, "Simulator token was not accepted");
    if (!response.ok) fail(502, "The agent could not verify this connection");
}

async function getChat(base, id) {
    const record = await simulatorRequest(base, "/api/cases/" + id);
    const roles = new Set(["customer", "agent", "human", "system"]);
    const transcript = (Array.isArray(record.transcript) ? record.transcript : []).filter(message =>
        roles.has(message?.who) && typeof message.text === "string" &&
        !(message.who === "customer" && message.text === record.pending_message)
    ).map(message => ({ speaker: message.who, text: message.text, turn: message.turn }));
    return {
        id,
        status: record.status,
        endReason: record.end_reason,
        language: record.language,
        simTime: record.sim_time,
        verified: record.verification?.verified === true,
        walletStatus: record.wallet_status,
        hasHandover: Boolean(record.handover?.priority),
        transcript,
    };
}

async function getQueue(base) {
    const staff = await simulatorRequest(base, "/api/staff");
    const queue = (Array.isArray(staff.queue) ? staff.queue : []).filter(item =>
        item && ["proposal", "handover", "ticket"].includes(item.kind)
    ).map(item => ({
        id: item.id,
        caseId: item.case_id,
        priority: item.priority,
        waitingMinutes: item.waiting_minutes,
        kind: item.kind === "proposal" ? "proposal" : "handover",
        action: item.action,
        reason: item.reason,
        durationHours: item.args?.hours,
    }));
    return { mode: staff.mode, simTime: staff.sim_time, queue };
}

function replyState(result) {
    return {
        suggested: typeof result.suggested === "string" ? result.suggested : "",
    };
}

export default defineEventHandler(async event => {
    setResponseHeader(event, "Cache-Control", "no-store");
    const method = getMethod(event);
    const resource = getRouterParam(event, "resource");
    const config = useRuntimeConfig(event);
    if (!((method === "GET" && getResources.has(resource)) || (method === "POST" && postResources.has(resource)))) {
        fail(404, "Unknown practice operation");
    }
    if (method === "POST") enforceLocalOrigin(event);
    await verifyAgentAccess(event, config);
    const base = simulatorOrigin(config);
    const clock = await simulatorRequest(base, "/clock");
    if (clock.practice !== true) fail(403, "Live practice is disabled outside simulator practice mode");

    if (resource === "queue") return getQueue(base);
    if (resource === "chat") return getChat(base, identifier(getQuery(event).id, "case ID"));

    const body = await readBody(event);
    if (!body || typeof body !== "object" || Array.isArray(body)) fail(400, "Invalid practice body");
    if (resource === "start") {
        const result = await simulatorRequest(base, "/api/chat/start", {
            case_type: option(body.caseType, caseTypes, "case type"),
            language: option(body.language, languages, "language"),
        });
        const id = identifier(result.case_id, "simulator case ID");
        return { caseId: id, ...replyState(result) };
    }
    if (resource === "say" || resource === "end") {
        const id = identifier(body.id, "case ID");
        if (resource === "end") {
            await simulatorRequest(base, "/api/chat/" + id + "/end", {});
            return { ok: true };
        }
        const result = await simulatorRequest(base, "/api/chat/" + id + "/say", {
            text: textField(body.text, 10000, "customer message"),
        }, 60000);
        return replyState(result);
    }
    if (resource === "mode") {
        const mode = option(body.mode, [["manual"], ["auto"]], "reviewer mode");
        await simulatorRequest(base, "/api/staff/mode", { mode });
        return getQueue(base);
    }

    const current = await getQueue(base);
    if (current.mode !== "manual") fail(409, "Switch the simulator to manual review before making a staff decision");
    if (!(typeof body.id === "string" && body.id.trim() && body.id.length <= 100) &&
        !Number.isSafeInteger(body.id)) fail(400, "Invalid review ID");
    const pending = current.queue.find(item => item.id === body.id);
    if (!pending) fail(409, "This item is no longer in the review queue");
    if (!allowedDecisions[pending.kind].has(body.decision)) fail(400, "Invalid decision for this item");
    await simulatorRequest(base, "/api/staff/decide", {
        id: pending.id,
        decision: body.decision,
        note: textField(body.note, 500, "review note", { optional: true }),
    });
    return getQueue(base);
});
