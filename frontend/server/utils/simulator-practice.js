export function enforceLocalOrigin(event) {
    const url = getRequestURL(event);
    if (!["127.0.0.1", "localhost", "[::1]"].includes(url.hostname) ||
        getRequestHeader(event, "origin") !== url.origin ||
        getRequestHeader(event, "sec-fetch-site") === "cross-site") {
        throw createError({ statusCode: 403, statusMessage: "Local same-origin practice requests only" });
    }
    if (getRequestHeader(event, "content-type")?.split(";")[0].trim() !== "application/json") {
        throw createError({ statusCode: 415, statusMessage: "A JSON practice request is required" });
    }
}

export async function simulatorRequest(base, path, body, timeout = 12000) {
    let response;
    try {
        response = await fetch(new URL(path, base), {
            method: body ? "POST" : "GET",
            headers: { Accept: "application/json", ...(body ? { "Content-Type": "application/json" } : {}) },
            body: body ? JSON.stringify(body) : undefined,
            redirect: "error",
            signal: AbortSignal.timeout(timeout),
        });
    } catch {
        throw createError({ statusCode: 502, statusMessage: "The local simulator could not be reached" });
    }
    const data = await response.json().catch(() => null);
    if (!response.ok) {
        const message = typeof data?.error === "string" ? data.error.slice(0, 240) : "The simulator rejected the request";
        throw createError({
            statusCode: response.status >= 400 && response.status < 500 ? response.status : 502,
            statusMessage: "Simulator request failed",
            data: { message },
        });
    }
    if (!data || typeof data !== "object") {
        throw createError({ statusCode: 502, statusMessage: "The simulator returned an invalid response" });
    }
    return data;
}

export function simulatorOrigin(config) {
    try {
        const base = new URL(config.simulatorApiBaseUrl);
        if (!["http:", "https:"].includes(base.protocol) || base.username || base.password || base.search || base.hash) {
            throw new Error("Invalid simulator origin");
        }
        return base;
    } catch {
        throw createError({ statusCode: 503, statusMessage: "Simulator origin is not configured" });
    }
}
