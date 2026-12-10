export async function practiceRequest(resource, token, { body, id, signal } = {}) {
    const endpoint = "/api/practice/" + resource + (id ? "?id=" + encodeURIComponent(id) : "");
    const guard = AbortSignal.timeout(70000);
    const response = await fetch(endpoint, {
        headers: {
            "X-Sim-Token": token,
            Accept: "application/json",
            ...(body ? { "Content-Type": "application/json" } : {}),
        },
        method: body ? "POST" : "GET",
        body: body ? JSON.stringify(body) : undefined,
        mode: "same-origin",
        cache: "no-store",
        credentials: "omit",
        signal: signal ? AbortSignal.any([signal, guard]) : guard,
    });
    const result = await response.json().catch(() => null);
    if (!response.ok) {
        throw new Error(result?.data?.message ?? result?.statusMessage ?? "The practice request failed.");
    }
    if (!result) throw new Error("The simulator returned an unreadable response.");
    return result;
}
