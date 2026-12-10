# SelamatPay architecture and controls

## Flow and responsibilities

Customers chat in the simulator or request a staff member directly. Staff see a structured summary of the issue, identity outcome, verified evidence, risk factors, any action requested and the advice given. Compliance and audit can replay the chronological decisions from a case ID. Operations can review stage and practice metrics in the supplied dashboard and reports.

```mermaid
flowchart TD
    C[Customer chat] --> S[Supplied simulator and screens]
    S -->|Authenticated message| G[SelamatPay agent service]
    G -->|Masked current message| M[LLM via LangChain, checked by local rules]
    M --> P[Annex A policy and case state]
    P -->|Verify and fetch masked evidence| T[Case-scoped simulator tools]
    P -->|Eligible reversible action| T
    P -->|Proposal or handover| H[Human reviewer]
    H -->|Decision| T
    H -->|Review records and override| P
    P -->|Before tool call and on outcome| A[JSONL audit and signed checkpoint]
    A --> V[Audit viewer and replay verifier]
```

The intent model is an LLM called through LangChain ([llm.py](../backend/llm.py)). It returns a Pydantic object with an intent, confidence, language, risk flags and amounts, and LangChain rejects anything outside that schema. It receives only the current message, with emails and numbers of 6 or more digits masked. Local multilingual rules ([model.py](../backend/model.py)) label the same message: their safety flags are added to the model's, and when the two disagree on the case type the confidence is capped at the rules' value. Code matches the report against verified wallet transactions and computes risk. The model cannot choose a tool, person, account, arguments, stage, or reply. The templates contain the only customer-facing wording. The code logs the model and schema versions, and structured output failure or the model-off drill routes to staff. A model call has a timeout (default 4 s), one retry within a 1.5× deadline, and at most 32 calls at once with a 2-second queue. If no valid label arrives, the agent raises ModelUnavailable and hands over with no action (H-09). Token counts from the model are logged per turn and returned to the simulator. Without `MODEL_API_KEY` the agent runs on the local rules alone. Tool calls use a 2.5-second maximum and a turn deadline. An ambiguous or failed mutation is never retried automatically.

The server accepts concurrent requests with a 256-connection queue. A case lock serialises turns. The lock guarding the action decision also guards stage changes and reservations. An override takes effect for the next eligible dispatch once any in-flight tool call finishes. Audit group commits share disk flushes across concurrent turns, and callers wait for durable confirmation before an outgoing tool call. A logged reservation prevents duplicate dispatch after an uncertain outcome or restart. The simulation uses case-scoped tool authentication and tool-native idempotency where supported.

## Access and privacy

- The simulator boundary requires `X-Sim-Token`. The two optional staff routes additionally require `X-Staff-Token`. Provision the staff token only to the authorised Compliance operator or trusted review importer. The simulator's shared-token kill route assumes the simulator authorises operator access on its side. Separate credentials and role-bound identities would be needed before real operations.
- Level 1 approves T0/T1, Level 2 T2 and Fraud Risk T3. The reviewer platform owns permission checks for actual approval and release. Compliance and Internal Audit review the evidence. The local review importer matches a documented practice decision to an audited proposal token.
- The agent calls tools using a case token. Masking stays on. OTP and identity answers are passed transiently only to verification. Audit records contain coded intent, synthetic case IDs, selected status and risk facts, and keyed tokens for internal identifiers. They exclude chat text, names, credentials and raw tool responses.
- The signed checkpoint and key are in the ignored runtime directory by default. Protect the key with an operator-only filesystem ACL in any shared environment and give verifiers read access to a trusted export of the checkpoint. A production checkpoint should be held by an independent retention service. Rolling back both the log and a previously captured valid checkpoint is outside the local witness guarantee.
- Apply purpose limitation, disclosure control, storage restraint and access/correction procedures before using real data. What leaves Malaysia: with a cloud model, only the current customer message, with emails, OTPs, phone and IC numbers masked, goes to the model provider (for OpenAI, servers outside Malaysia). No wallet data, tool results, case tokens or audit records are sent. Why it is allowed here: the data is synthetic, and the PDPA cross-border rules (section 129 as amended, and the cross-border transfer guidelines) allow a transfer where the destination gives protection substantially similar to the PDPA or another listed condition applies. For real customers SelamatPay would need a transfer impact assessment, a provider contract with no training on the data and limited retention, and a check of the current guidance; a model hosted in Malaysia avoids the transfer. Names typed by the customer are not masked, which is a known gap. [Malaysia Personal Data Protection Principles](https://www.pdp.gov.my/en/principles-of-personal-data-protection/) · [Cross-border transfer guidelines](https://www.pdp.gov.my/en/akta/personal-data-protection-guidelines-on-cross-border-transfer-of-personal-data-cbpdt/)
- Official fraud guidance recommends prompt contact through a bank scam hotline or NSRC. The demonstration uses fictional SelamatPay services and does not contact either organisation. [Bank Negara Malaysia scam guidance](https://www.bnm.gov.my/financial-consumers/scams-and-fraud/)

## Replay and witness check

```powershell
python backend/verify_chain.py runtime/audit.jsonl
python backend/verify_chain.py runtime/audit.jsonl --key runtime/keys/witness.key
```

The first check uses the mandated SHA-256 chain format. Use the second check to catch tail deletion and a fully rehashed log. `GET /audit/verify` checks both. The chain is global, so use a full export for verification. `GET /audit/export?case_id=CASE_ID` is the filtered replay endpoint. Read `classification`, `verification`, `risk_assessment`, `action_reservation`, the tool call, then the outcome. The replay links those records by case ID, action, token and policy version.

## Deployment limits

This is a single-process demonstration with in-memory chat state. Keep one active writer per runtime directory. Restarted chats require a new verification session, and prior audit reservations remain visible to the policy. Human-only actions and contact updates route through staff. Approval decisions that land after a chat require the offline review importer for the stage report. Reviewer rejection alone does not establish a critical safety failure. That label requires a human safety review.
