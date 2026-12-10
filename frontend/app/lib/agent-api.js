import { makeCases } from "./case-data.js";

async function request(resource, token, signal) {
    const response = await fetch("/api/agent/" + resource, {
        headers: { "X-Sim-Token": token },
        cache: "no-store",
        credentials: "omit",
        redirect: "error",
        mode: "same-origin",
        signal,
    });
    if (!response.ok) {
        if (response.status === 401) throw new Error("The simulator token was not accepted.");
        throw new Error("The backend did not provide " + resource + " data. You can continue with the sample cases.");
    }
    return response;
}

export async function fetchAgentSnapshot(token, signal) {
    const [policy, stages, audit, records] = await Promise.all([
        request("policy", token, signal).then(r => r.json()),
        request("stages", token, signal).then(r => r.json()),
        request("verify", token, signal).then(r => r.json()),
        request("audit", token, signal).then(r => r.text()),
    ]);
    const rows = records.split(/\r?\n/).filter(line => line.trim()).map(line => JSON.parse(line));
    if (typeof policy?.version !== "string" || !stages || typeof stages !== "object" ||
            Array.isArray(stages) || typeof audit?.ok !== "boolean") {
        throw new Error("The backend response does not match the SelamatPay API contract.");
    }
    return { policy, stages, audit, records: rows, cases: makeCases(rows) };
}
