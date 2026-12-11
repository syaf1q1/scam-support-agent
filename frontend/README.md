# SelamatPay frontend

The SelamatPay workspace runs as a standalone Nuxt application. Home links the case monitor, case register, scripted customer chat, review queue, audit explorer, operations and policy. The sample workflow remains usable while the backend is offline.

## Run locally

Use a Node.js version supported by the Nuxt version in the lockfile. Run these commands from this directory.

    npm ci
    npm run dev

Open http://127.0.0.1:3000. To check the production build, run npm run build and then npm run preview.

## Connect to the backend

Copy .env.example to .env if the local agent or simulator uses a different URL. For production, supply the same variables in the server environment. When the replacement backend is ready, set NUXT_AGENT_BASE_URL to its HTTP base URL. An optional API path prefix is supported.

The browser uses four same-origin GET routes under /api/agent. The Nuxt adapter in server/api/agent/[resource].get.js maps them to the current backend contract.

| Nuxt route | Backend route | Format |
| --- | --- | --- |
| /api/agent/policy | /policy | JSON with version and rules |
| /api/agent/stages | /stages | JSON keyed by action ID |
| /api/agent/verify | /audit/verify | JSON with a Boolean ok field |
| /api/agent/audit | /audit/export | JSON Lines |

Select **Sample data**, enter the local backend's simulator token, then choose **Connect live**. The adapter forwards the tab's X-Sim-Token on those four read-only routes. Live practice chat and staff decisions go through the simulator’s public practice interfaces. If the replacement backend changes its auth or response shape, update the adapter and the parser in app/lib before connecting it.

## Demo flow

Open **Customer chat**, send the pending payment report, complete sample verification and open the case in the register. In **Review queue**, try a sample approval, then use **Audit** to find the decision or open the case and select **Audit trail → Replay**. Sample conversations and decisions stay in the current tab. Use Live practice for a case handled by the running agent.


## Simulator case monitor

Open **Home → Practice tools** in the Nuxt workspace or visit http://127.0.0.1:3000/?view=monitor. The supplied simulator must be running for this screen. It displays the simulator clock and latest runs. Use it to send cases, start or stop automatic practice cases, send practice tactics, create bursts, run practice sets, or replay a case.

Set NUXT_SIMULATOR_API_BASE_URL if the simulator API uses a different local origin. The connection check uses NUXT_SIMULATOR_AGENT_URL, which is the address of the agent as seen from the Docker simulator. It defaults to http://host.docker.internal:9000. Change it when the replacement backend uses a different port.

The Nuxt monitor sends only the listed practice requests to the supplied simulator. Practice controls stay disabled when the simulator leaves practice mode. Review approvals and full case results remain available in the supplied screens.


## Live customer chat and staff review

Start the agent and supplied simulator, then open **Customer chat → Live practice** in Nuxt. Enter the simulator token from the agent's local .env file. The live practice routes are available when the supplied simulator is in practice mode and can verify the agent token. Use the generated messages and sample verification replies in the fictional simulator.

To make staff decisions yourself, open **Review queue**, select **Manual**, and choose **Apply mode**. This changes the reviewer mode for the entire practice simulator. Return to **Customer chat**, start a pending payment case and send the suggested messages. **Review this case** filters the staff queue to that conversation. Proposal approvals and rejections and handover acceptance are recorded by the simulator. **Refresh queue** updates the view when a case is awaiting staff.

Practice chat and review state comes from the simulator, and the separate audit view reflects records available from the agent. Some simulator reviewer decisions reach the agent audit only after a subsequent turn or review import. The Nuxt bridge does not expose wallet tools or staff overrides.
