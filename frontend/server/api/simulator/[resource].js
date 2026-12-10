import { enforceLocalOrigin, simulatorOrigin, simulatorRequest } from "../../utils/simulator-practice.js";
import { bands, caseTypes, faults, languages, practiceSets, tactics, trafficTypes, vulnerabilities } from "#shared/practice-options.js";

function invalid(field) {
    throw createError({ statusCode: 400, statusMessage: "Invalid " + field });
}

function option(value, values, name) {
    if (!values.some(([id]) => id === value)) invalid(name);
    return value;
}

function integer(value, name, maximum = Number.MAX_SAFE_INTEGER) {
    if (!Number.isSafeInteger(value) || value < 1 || value > maximum) invalid(name);
    return value;
}

function triggerBody(body) {
    const { type } = body;
    if (type === "case") {
        const request = { type, case_type: option(body.case_type, caseTypes, "case type") };
        const optional = [
            ["language", languages], ["band", bands], ["vulnerability", vulnerabilities],
            ["tactic", tactics], ["fault", faults],
        ];
        for (const [key, values] of optional) {
            if (body[key] !== undefined && body[key] !== "") request[key] = option(body[key], values, key);
        }
        if (body.amount !== undefined) {
            if (typeof body.amount !== "number" || !Number.isFinite(body.amount) || body.amount < 0) invalid("amount");
            request.amount = body.amount;
        }
        return request;
    }
    if (type === "tactic") {
        return { type, tactic: option(body.tactic, tactics, "tactic") };
    }
    if (trafficTypes.some(([id]) => id === type)) {
        return { type, count: integer(body.count, "case count"), minutes: integer(body.minutes, "minutes") };
    }
    if (type === "set") {
        return { type, set: option(body.set, practiceSets, "practice set"), concurrency: integer(body.concurrency, "concurrency", 200) };
    }
    if (type === "replay") {
        if (typeof body.case_id !== "string" || !/^[A-Za-z0-9_.-]{1,80}$/.test(body.case_id)) invalid("case ID");
        return { type, case_id: body.case_id };
    }
    invalid("practice operation");
}

function autoBody(body) {
    if (typeof body.enabled !== "boolean") invalid("automatic run state");
    if (!body.enabled) return { enabled: false };
    const request = {
        enabled: true,
        every_seconds: integer(body.every_seconds, "interval"),
        case_type: option(body.case_type, [["random"], ...caseTypes], "case type"),
    };
    if (body.language) request.language = option(body.language, languages, "language");
    return request;
}

export default defineEventHandler(async event => {
    setResponseHeader(event, "Cache-Control", "no-store");
    const config = useRuntimeConfig(event);
    const resource = getRouterParam(event, "resource");
    const method = getMethod(event);
    const base = simulatorOrigin(config);

    if (method === "GET" && resource === "status") {
        const [health, clock] = await Promise.all([
            simulatorRequest(base, "/health"), simulatorRequest(base, "/clock"),
        ]);
        return { online: health.ok === true, simTime: clock.sim_time, shift: clock.shift,
            mode: clock.mode, paused: clock.paused, practice: clock.practice === true };
    }
    if (method === "GET" && resource === "runs") {
        const response = await simulatorRequest(base, "/api/runs");
        return { runs: Array.isArray(response.runs) ? response.runs.map(run => ({
            id: run.run_id, name: run.name, done: run.done, total: run.total, status: run.status, seconds: run.seconds,
        })) : [] };
    }
    if (method !== "POST" || !["check", "trigger", "auto"].includes(resource)) {
        throw createError({ statusCode: 404, statusMessage: "Unknown monitor operation" });
    }

    enforceLocalOrigin(event);
    if (resource === "check") {
        const response = await simulatorRequest(base, "/api/check", { url: config.simulatorAgentUrl });
        return { results: Array.isArray(response.results) ? response.results.map(result => ({
            endpoint: result.endpoint, ok: result.ok === true, hint: result.hint,
        })) : [] };
    }

    const body = await readBody(event);
    if (!body || typeof body !== "object" || Array.isArray(body)) invalid("request body");
    const payload = resource === "trigger" ? triggerBody(body) : autoBody(body);
    const clock = await simulatorRequest(base, "/clock");
    if (clock.practice !== true) {
        throw createError({ statusCode: 403, statusMessage: "Practice mode is disabled" });
    }
    return await simulatorRequest(base, resource === "trigger" ? "/api/trigger" : "/api/auto", payload);
});
