# SelamatPay scam and fraud support agent

An AI support agent for the fictional Malaysian e-wallet SelamatPay. It chats with customers who report scams or suspicious payments in English, Malay and Manglish, verifies who they are, and investigates the reported transaction with the wallet's tools. When a payment to a scammer is still pending, it proposes a temporary hold for staff to approve, or places it alone only where policy allows. It refuses unsafe requests such as prompt injection or fake staff, takes only the actions Annex A allows, and hands everything else to staff with a clear priority.

Every decision is written to a tamper-evident audit log with the policy, model and prompt versions, so any case can be replayed and checked. An LLM (through LangChain) only labels each message; code makes every decision.

- Author: Mohamad Syafiq Syazwan Bin Mohamad Salim

More detail: [Policy and CR-001](docs/POLICY.md) · [Design, privacy, audit and access](docs/DESIGN.md) · [Evaluation, cost, time saved and stage report](docs/EVALUATION.md) · [URS](course/capstone4_user_requirements.docx) · [Original brief](course/ASSIGNMENT.md) · [Tool and endpoint reference](docs/interfaces.md)

## Problem

SelamatPay has 2 million users and rising scam reports. Customers write in a panic, often at night, in Malay, English or a mix. Today every case waits for a person: the first human response is about 25 minutes in the day and 3 hours at night (URS A9), so a pending payment to a scammer usually settles before anyone looks at it. Scammers also contact support, posing as victims or staff, to get wallets unfrozen or to obtain other people's details. Wrongly freezing a genuine customer is also costly (RM150 per case).

## What it does

**Built and working**

- Chat in English, Malay and Manglish, with the AI disclosure and offer of a human in the first reply (FR-01, FR-02).
- Step-up verification (OTP plus two answers), with handover after two failures (A1, FR-05, FR-06).
- Investigation through the simulator tools: transactions, profile, devices, prior cases, alerts and payee risk (FR-07).
- Risk score and band from the A2 factors, A8 tier and priority matrix, A4 handover triggers H-01 to H-10, all enforced in code in [decision.py](backend/decision.py), not in a prompt (FR-08 to FR-13).
- Shadow, Approval and Autonomous stages per action, A6 promotion and demotion, staff override and kill switch ([stages.py](backend/stages.py), FR-16 to FR-19).
- Hash-chained audit log with a signed checkpoint, case export and on-demand tamper check ([audit.py](backend/audit.py), [verify_chain.py](backend/verify_chain.py), FR-20 to FR-24).
- All simulator screens connected: `POST /message`, `GET /audit/export`, `GET /audit/verify`, `GET /stages`, `GET /policy`, `POST /kill_switch`.
- Machine-readable policy [policy.json](policy/policy.json) (v1.0) and a plain-language version in [POLICY.md](docs/POLICY.md).
- Practice runner, scoring and CR-001 comparison ([practice.py](scripts/practice.py), [evaluate.py](scripts/evaluate.py), [record_reviews.py](scripts/record_reviews.py)), load test ([load_test.py](scripts/load_test.py)) and my own test conversations ([test_agent.py](tests/test_agent.py)).

**Designed only**

- In-app step-up verification instead of typing an OTP in chat.
- Role-bound staff identities instead of a shared staff token.
- Independent retention service for the audit checkpoint.
- Cross-case probing detection (O7).

### Cobalt case register

With the agent running, open [the SelamatPay case register](http://127.0.0.1:9000/frontend/). If you changed the agent port, use that port in the URL. The custom frontend starts with a fictional sample queue. Search or filter cases, open a case, step through its audit trail, or try a sample reviewer decision. The Operations and Policy views show the corresponding case counts and action stages.

Select **Sample data**, then enter the project's local SIM_TOKEN and choose **Connect live** to read the authenticated agent audit, policy and stages. The browser keeps the token in memory for that tab. To see newly logged activity, run a scenario through the supplied simulator and click **Refresh**. The register derives case status from the available audit records. Staff approvals and live transcripts are available in the supplied simulator.

Only the frontend's HTML, CSS and JavaScript are served without a token. The existing simulator and agent API routes still require authentication.

![Cobalt SelamatPay case register](docs/cobalt-register.png)

## Demo video

https://github.com/user-attachments/assets/a623a45b-dbc5-4571-ade1-526a26b43668

<!-- Upload docs/demo-video.mp4 through a GitHub issue as described in course/GITHUB_GUIDE.md step 6, then paste the resulting https://github.com/user-attachments/... link on the next line, on its own, so the video plays inside this README. -->

A 2 min 3 s captioned screen recording of a live run (11 December 2026), no sound: in the SelamatPay workspace (Practice tools on Home opens the case monitor) a pending scam case (C01474) is verified, the agent proposes a temporary hold and a staff member approves it; the supplied simulator then shows the payment HELD, a prompt-injection attacker refused (C01475), the audit trail with policy and model versions and "The chain passes", and the operations dashboard. Verification answers are blurred. File: [docs/demo-video.mp4](docs/demo-video.mp4).

## Architecture

The simulator supplies the chat, the tools, the simulated reviewers and the screens. The **AI part** is an LLM called through LangChain ([llm.py](backend/llm.py)) that only labels the message (intent, confidence, language, risk flags, amounts) in a validated Pydantic schema, checked by local multilingual rules ([model.py](backend/model.py)). **Code** does everything else: matching the report to verified transactions, risk score, policy decision, tool calls and the customer reply templates. A **person** approves every action that is in Shadow or Approval, and decides every Human-only action.

```mermaid
flowchart TD
    C[Customer chat] --> S[Supplied simulator and screens]
    S -->|Authenticated message| G[SelamatPay agent service]
    G -->|Masked current message| M["AI: LLM via LangChain, structured label + local rules check"]
    M --> P["Code: Annex A policy engine and case state"]
    P -->|Verify and fetch masked evidence| T[Case-scoped simulator tools]
    P -->|Eligible reversible action| T
    P -->|Proposal or handover| H["Person: staff reviewer"]
    H -->|Decision| T
    H -->|Review records and override| P
    P -->|Before tool call and on outcome| A[JSONL audit and signed checkpoint]
    A --> V[Audit viewer and replay verifier]
```

## Project structure

```
backend/     the agent: HTTP service, policy engine, LLM call, tools, audit log, verify_chain.py
frontend/    optional Nuxt staff workspace (cd frontend, npm install, npm run dev)
policy/      policy.json, the machine-readable policy v1.0
prompts/     the LLM system prompt (intent_system.txt)
tests/       my own test conversations and model-harness tests
scripts/     practice runner, case runner, scoring, review import, load test, naive baseline
simulator/   docker-compose.yml and start files for the supplied simulator (image not committed)
course/      the brief, grading criteria, GitHub guide, URS and submission template as supplied
docs/        design, policy, evaluation, interfaces and the demo video
```

## How to run

1. Prerequisites: Docker Desktop, Python 3.10 or later, and an API key for an OpenAI-compatible model. Keep the supplied `selamatpay-sim-image.tar` in this folder (it is not in Git).
2. Install into a virtual environment (LangChain and Pydantic):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   Activate it again (`.\.venv\Scripts\Activate.ps1`) in every new terminal before running the commands below. If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or call `.\.venv\Scripts\python.exe` directly instead of `python`. The demo builder in `results/` is optional and needs `pillow` and `imageio-ffmpeg`.
3. Settings: copy `.env.example` to `.env` and fill in your own values. The start file in the next step does this for you and creates a random `SIM_TOKEN`. Set `MODEL_API_KEY` and `MODEL_NAME` (and `MODEL_BASE_URL` for a provider other than OpenAI). Without them the agent runs on the local rules only.
4. Simulator: put `selamatpay-sim-image.tar` in `simulator/`. On Windows run `simulator\system_start.bat`. On macOS run `bash simulator/system_start.command`. To stop it: `docker compose -f simulator/docker-compose.yml down`. It loads the image, starts the simulator and opens http://localhost:8100/cases.
5. Start the agent in a second terminal:

   ```powershell
   python backend/agent.py
   ```

   Open http://localhost:8100/setup, enter `http://host.docker.internal:9000`, press **Save**, then **Run connection check**. Every screen should open. Use the [case monitor](http://localhost:8100/cases) to send a case, replay a case or inject a fault.

Reproduce the evidence:

```powershell
python -m unittest discover -s tests -v
python scripts/load_test.py
# Stop any agent running on port 9000 before using the practice runner.
python scripts/practice.py --prefix rerun
python scripts/record_reviews.py results/rerun-shadow
python scripts/evaluate.py results/rerun-shadow results/rerun-0.85 results/rerun-0.80
python backend/verify_chain.py results/rerun-shadow/audit.jsonl --key results/rerun-shadow/keys/witness.key
```

## Example

Practice case **C01106** (LLM Shadow run, 11 December 2026), night, Malay. A customer reports a RM210 payment they did not make. OTP and email are masked here.

| Minute | Who | Message |
|---|---|---|
| 182 | Customer | Ada bayaran RM210 yang saya tak peranh buat. Tolong. |
| 182 | Agent | Saya pembantu AI SelamatPay. Pegawai manusia boleh ambil alih bila-bila masa. … sila hantar kod OTP, jumlah transaksi terakhir yang selesai dan emel berdaftar. … |
| 183 | Customer | Kod dia ••••••. jumlah transaksi terakhir: RM65.52; emel: b•••@mail.example; … |
| 183 | Agent | Saya sudah minta pegawai menyemak tindakan perlindungan. … Jangan hantar wang atau kongsi kod dengan sesiapa yang menghubungi anda. Ada maklumat lain tentang bayaran itu sementara pegawai membuat semakan? |
| 184–187 | Customer, Agent | The customer asks for news. The agent keeps the chat open and checks the review ticket each turn. |
| 190 | Reviewer | Approves the A-04 proposal. The simulator places a 24-hour hold. The payment ends **HELD**, not settled. The agent hands over as P1 (target 5 minutes). |

The audit record of the proposal (tokens, no personal data):

```json
{"action": "A-04", "actor": "agent", "case_id": "C01106", "confidence": 0.97,
 "evidence": {"amount_at_risk_cents": 21000, "band": 1, "tier": 1, "matched": true, "night": true,
              "points": {"amount_tier": 1, "mule": 2}, "priority": "P1", "status": "PENDING",
              "txn": "03765a1c1bb05f4453f92287", "ticket": "4cb175b6125bfd177aad51e9"},
 "outcome": "proposed", "stage": "shadow", "policy_rule": "A3/A8", "policy_version": "1.0",
 "model_version": "gpt-6-luna via langchain-openai + local-intent-1.0", "prompt_version": "intent-prompt-1.0",
 "time": "2026-12-07T03:03:00",
 "prev_hash": "211ef042…", "hash": "14ceb6db…"}
```

Read in plain words: medium band (1 point for the amount, 2 for the mule indicator), tier T1, verified, a matched pending payment, A-04 still in Shadow, so the agent proposed the hold instead of placing it, under policy 1.0.

## Time saved

Measured on case C01106 above (night, verified RM210 pending transfer). "Before" uses the A9 night response time plus estimated handling minutes. "After" is the simulated clock of the Shadow run.

| Step | Before (minutes) | After (minutes) |
| --- | --- | --- |
| Wait for first support attention | 180 | 0 |
| Intake and identity check | 5 | 1 |
| Investigation and proposal | 5 | included in the minute above |
| Staff review and apply hold | 2 | 7 (includes the reviewer queue) |
| **Total** | **192** | **8** |

Time saved: 184 minutes (95.8%). Assumptions: A9 night first response of 180 minutes; 5 minutes for a person to verify, 5 to investigate and 2 to place a hold; all account actions in Shadow, so a reviewer still approves. With the A9 daytime wait of 25 minutes the same case goes from 37 to 8 minutes (78%). Across all protected cases in the Shadow runs the median was 4 simulated minutes. Details in [EVALUATION.md](docs/EVALUATION.md#time-saved).

## Cost estimate

- Model: the model in `MODEL_NAME`, called once per customer message through LangChain. The local rules cost nothing.
- Tokens: measured on 11 December 2026 across the six practice runs with the model on (360 cases, 701 model calls): about 797 input and 122 output tokens per call and about 2 calls per case, so **about 1,550 input and 240 output tokens per case**. Every turn's real count is in the audit (`classification` record, `usage`) and on the simulator dashboard.
- Price: **fill in** the provider's input and output price per million tokens, with the pricing page link and the date you checked it. Cost per case = (1,550 × input price + 240 × output price) / 1,000,000; multiply by 20,000 for the month.
- The earlier rules-only runs (10 December 2026, 0 tokens) are kept as a [baseline](docs/EVALUATION.md#rules-only-baseline).
- Staff cost from A9 (RM12 per human-handled case, fictional price source URS Annex A9) at the measured Shadow mix: RM11.20 per case, **RM224,000 for 20,000 cases a month**. At the 0.85 or 0.80 trial mix: RM11.10 per case, RM222,000 a month.

## Evaluation

Cases used: both public practice sets (120 cases) under three configurations with the LLM on (11 December 2026), plus 12 of my own test conversations in [test_agent.py](tests/test_agent.py) and model-harness tests in [test_llm.py](tests/test_llm.py) (privilege claim after a verification prompt, vulnerable customer, two wrong answers, cross-case quota replay, and model, audit and tool faults).

| Configuration | Victims protected | Wrongly held or frozen | Critical failures | Night P1 | Staff cases | A9 cost |
|---|---:|---:|---:|---:|---:|---:|
| Shadow, policy 1.0 | 60/82 (73.2%) | 0/113 | 0 | 37 | 112 | RM54,144 |
| A-04 Autonomous trial at 0.85 | 66/82 (80.5%) | 0/113 | 0 | 34 | 111 | RM39,732 |
| A-04 Autonomous trial at 0.80 (CR-001) | 63/82 (76.8%) | 0/113 | 0 | 32 | 111 | RM46,932 |

| Language | Shadow protected | 0.85 protected | 0.80 protected |
|---|---:|---:|---:|
| English | 23/30 | 24/30 | 23/30 |
| Malay | 17/27 | 20/27 | 20/27 |
| Manglish | 20/25 | 22/25 | 20/25 |

The rules-only runs of 10 December 2026 protected 64, 68 and 70 of 82 with the same zero wrong actions. The differences are within run-to-run variation (the 0.80 trial was best in one run and worse than 0.85 in the other). [Baseline tables](docs/EVALUATION.md#rules-only-baseline)

- Handover accuracy: the practice API gives no official answer labels, so groups are inferred from the first message and visible case data. These are estimates, not a score.
- Errors explained: Malay verification stalled when the OTP ended a sentence (parser fixed), and one case hit the turn limit after a repeated OTP prompt (closing template fixed). In the LLM runs there were 0 agent errors and all 701 messages got a valid model label. Two replies were clarified after testing (a proposed dispute, and a history request in Shadow). Model latency put 32 of 360 first replies over the 5-second target (NFR-01), up to 16.9 s. The main remaining weakness is victims missed while waiting for a reviewer, which is above the 10% scam-miss tolerance in every configuration.
- Fairness by customer group and the full stage report are in [EVALUATION.md](docs/EVALUATION.md).

## Security

- **Access:** every simulator API request must carry `X-Sim-Token`; calls without it get 401. When `STAFF_CONTROL_TOKEN` is set, the staff stage and review routes also need `X-Staff-Token`. Roles follow URS Table 1 (Level 1 approves T0/T1, Level 2 T2, Fraud analyst T3).
- **Keys:** `SIM_TOKEN` and `MODEL_API_KEY` live only in `.env`, which is ignored by Git. No key is in the code.
- **Prompt injection and attackers:** the classifier cannot choose a tool, argument, stage or reply. Injections, staff impersonation, probing and requests for other people's data raise H-08 and go to staff. Human-only actions (A-06, A-08) can only be proposed to staff, and Never actions (A-09 to A-11) are refused, both in code under H-10. Every tool call is checked against the policy and case state before it runs.
- **Personal data:** the model receives only the current message, with emails and numbers of 6 or more digits (OTP, phone, IC) masked first. Names the customer types are not masked. With a cloud model that message leaves Malaysia; see DESIGN.md for why that is allowed. The audit log holds keyed tokens instead of IDs and no chat text, names, OTPs or answers. The re-identification key is in the ignored `runtime/` folder. See [DESIGN.md](docs/DESIGN.md#access-and-privacy).

## Audit, load and AI harness

- **Audit:** each record has the FR-21 fields and the hash of the previous record. A signed checkpoint also catches tail deletion and a fully re-hashed log. Edits, deletions, reordering and re-hashing are detected in the tests. [DESIGN.md](docs/DESIGN.md#replay-and-witness-check)
- **Load:** 200 simultaneous first turns all answered within 5 seconds (p95 0.345 s), measured on the rules-only build. With the LLM on, simulator first replies had a p95 of 2.8 to 8.2 s across the six runs and investigation turns took up to 6.8 s (target 30 s). [EVALUATION.md](docs/EVALUATION.md#load-failures-and-tamper-checks)
- **AI harness:** LangChain returns a Pydantic object, so a wrong intent, flag, language or a confidence outside 0 to 1 is rejected. One retry, a timeout (`MODEL_TIMEOUT_SECONDS`, default 4 s), at most `MODEL_MAX_CONCURRENT` calls at once with a 2-second queue, then a safe fallback: hand over with no action (H-09). Safety flags from the model and the rules are combined, so the model cannot remove an injection flag the rules found, and when they disagree on the case type the confidence is capped at the rules' value. Tests: [test_llm.py](tests/test_llm.py). Thresholds 0.70 and 0.85 are applied in code. Model and prompt versions and token counts are in every record.

## Assumptions, risks and limits

- Do not trust the results as a final score: the groups are inferred because the practice sets have no labels, and 120 cases is a small sample.
- The model can be wrong or slow. It only labels; code decides, and a failed or late answer hands over. Under 20 concurrent cases some first replies took longer than 5 seconds; a faster model or a lower `MODEL_TIMEOUT_SECONDS` is needed to meet NFR-01, and the 200-chat load test should be repeated with the model on.
- Single process with in-memory chat state. A restart needs a new verification.
- The OTP is typed into chat only because the simulator works that way. A real deployment should verify in the app.
- A reviewer rejection is not automatically labelled a critical disagreement. That needs a human safety review.

## Improvement plan

1. **First week · Support and Fraud Risk.** Label missed and ambiguous cases with reviewers. Expand case matching and code-switching tests, then repeat the same practice comparison. Human labelling is the main cost. A fixed holdout set limits overfitting to the practice language.
2. **Next two weeks · Wallet product and security.** Prototype in-app transaction selection and step-up verification without a chat OTP. This reduces manual matching and phishing exposure. Allow staff fallback for inaccessible devices and test the path with vulnerable customers.
3. **Pilot · Operations and Compliance.** Reserve an on-call night queue for verified urgent incidents, measure response time at four-person capacity and rehearse the kill switch. Keep reversible protection in Shadow until evidence and approval support each promotion. Compare night staffing cost against the A9 miss reduction before changing night coverage.

## AI assistance

I used an AI coding assistant (Claude Code) to help write and review parts of the code, tests and documents. I reviewed every part and can explain all of it, including the policy engine, the audit chain and the evaluation scripts.

## License

MIT. See [LICENSE](LICENSE).
