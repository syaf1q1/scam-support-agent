const resources = {
    policy: "/policy",
    stages: "/stages",
    verify: "/audit/verify",
    audit: "/audit/export",
};

export default defineEventHandler(async event => {
    const resource = getRouterParam(event, "resource");
    if (!Object.hasOwn(resources, resource)) {
        throw createError({ statusCode: 404, statusMessage: "Unknown agent resource" });
    }

    setResponseHeader(event, "Cache-Control", "no-store");
    setResponseHeader(event, "X-Content-Type-Options", "nosniff");
    const token = getRequestHeader(event, "x-sim-token");
    if (!token) {
        throw createError({ statusCode: 401, statusMessage: "Simulator token required" });
    }

    let url;
    try {
        const configured = useRuntimeConfig(event).agentBaseUrl;
        const base = new URL(configured.endsWith("/") ? configured : configured + "/");
        if (!["http:", "https:"].includes(base.protocol) || base.username || base.password || base.search || base.hash) {
            throw new Error("Invalid backend URL");
        }
        url = new URL(resources[resource].slice(1), base);
    } catch {
        throw createError({ statusCode: 503, statusMessage: "Agent origin is not configured" });
    }

    let reply;
    try {
        reply = await fetch(url, {
            method: "GET",
            headers: { "X-Sim-Token": token, "Accept": resource === "audit" ? "application/x-ndjson" : "application/json" },
            redirect: "error",
            signal: AbortSignal.timeout(8000),
        });
    } catch {
        throw createError({ statusCode: 502, statusMessage: "Agent is unreachable" });
    }

    if (!reply.ok) {
        throw createError({
            statusCode: reply.status === 401 || reply.status === 403 ? 401 : 502,
            statusMessage: reply.status === 401 || reply.status === 403
                ? "Simulator token was not accepted" : "Agent could not provide this resource",
        });
    }

    setResponseHeader(event, "Content-Type", resource === "audit"
        ? "application/x-ndjson; charset=utf-8" : "application/json; charset=utf-8");
    return await reply.text();
});
