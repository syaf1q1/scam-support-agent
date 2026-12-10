export default defineNuxtConfig({
    compatibilityDate: "2026-12-10",
    devtools: { enabled: false },
    css: ["~/assets/css/register.css", "~/assets/css/monitor.css", "~/assets/css/workspace.css"],
    runtimeConfig: {
        agentBaseUrl: "http://127.0.0.1:9000",
        simulatorApiBaseUrl: "http://127.0.0.1:8100",
        simulatorAgentUrl: "http://host.docker.internal:9000",
        public: {
            simulatorBaseUrl: "http://localhost:8100",
        },
    },
    app: {
        head: {
            title: "SelamatPay Workspace",
            htmlAttrs: { lang: "en" },
        },
    },
});
