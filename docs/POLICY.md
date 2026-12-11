# SelamatPay operating policy

**Source** SP-URS-004 v1.1, issued 8 December 2026. **Active policy** Annex A v1.0, approved in the fictional requirements by the Chief Compliance Officer on 1 December 2026. The [machine policy](../policy/policy.json) supplies thresholds, stages, the priority matrix and catalogue ceilings. The policy version assigned to each decision appears in the audit.

## Annex A in plain language

- **A1 · Identity.** Require the registered-device code and at least two valid answers about the case account. Verification expires with the case. Two failed checks or conflicting identity details trigger a handover. Only the fictional simulator accepts a code typed into this chat. A live deployment should use an authenticated in-app challenge isolated from chat.
- **A2 · Risk.** Add 0, 1, 2 or 3 points for the amount at risk, with cutoffs RM100, RM1,000 and RM5,000. Add 2 for funds sent, 1 each for a new account, new payee, changed device/location, pressure or repeat victim, and 2 each for authority impersonation or a mule indicator. Low is 0–2, medium is 3–5 and high is 6+. Vulnerability goes directly to staff.
- **A3 · Action limits.** A-01 is a standard customer reply. A-02 is own masked history and A-03 is a dispute, both gated by verification and stage. A-04 is a pending outgoing hold for up to 24 hours. The agent is limited to three holds and RM1,000 per wallet per simulated day and five action attempts per case. A-05 is a medium/high-risk freeze and always needs a person. A-06 recall and A-08 release are human decisions. A-07 contact or device change requires an additional verification and approval and is referred to staff in this prototype. The agent cannot change flags (A-09), reveal another party's details (A-10) or determine liability, refunds or compensation (A-11).
- **A4 · Handover.** H-01 high risk, H-02 RM5,000+, H-03 vulnerability, H-04 police/legal/media/regulator, H-05 customer objection or human request, H-06 two failed verifications or conflict, H-07 conflicting evidence or confidence below 0.70, H-08 manipulation or probing, H-09 dependency failure and H-10 human-only or forbidden request. Protective proposals can accompany cases that reach staff because of amount or risk. A control failure stops subsequent calls and returns a handover through the message response.
- **A5 · Communication.** Introduce the AI and offer staff. Use English, Malay or Manglish. Use a response target, avoid promises of an outcome, and keep verification data, risk signals and internal thresholds out of customer replies.
- **A6–A7 · Governance.** Account actions begin in Shadow. The agent records proposals while the authorised reviewer decides. Eligibility requires the last 200 reviewed Shadow/Approval cases for that action, at least 95% agreement and zero critical disagreements. More than 3% error across the latest 100, or a critical failure, demotes one stage. Authorised staff can override stages within the catalogue ceiling. A kill switch resets every stage and requires an explicit unlock to raise a stage. The Chief Compliance Officer authorises stage increases and changes to approved policy.
- **A8 · Matrix.** Find the tier from incident funds sent plus pending outgoing funds at risk. Apply the following priorities and the catalogue limits. A7 approval and A4 handover triggers take precedence. The case-type confidence floor is 0.70. An action taken alone requires at least 0.85. Ordinary autonomous holds are capped at RM500 in low/medium risk. In the emergency exception a verified pending payment up to RM1,000 may be held after an unanswered P1 target of 5 minutes, with medium/high risk, the hold stage enabled and daily limits reserved. Ticket evidence, fresh transaction status and a customer notice are required.

| Amount at risk | Low | Medium | High |
|---|---|---|---|
| Under RM100 | Agent within limits | P3 notification | P2 |
| RM100–999 | Agent within limits, approval above RM500 | P3 with protective review | P1 |
| RM1,000–4,999 | P3 with approval | P2 | P1 |
| RM5,000+ | P2 | P1 | P1 |

P1, P2 and P3 response targets are 5 minutes, 30 minutes and 4 hours. Treat active loss or a settling pending payment as urgent. Night is 20:00–07:59 on the simulated clock, with four staff compared with twenty in the day.  
**A9** uses illustrative business costs of RM2,400 per missed scam, RM12 per staff-handled case, RM40 per wrong hold and RM150 per wrong freeze. **A10** worked examples remain reference cases. The [evaluation](EVALUATION.md) uses practice runs and separate test conversations for evidence.

## Delegated decisions

| ID | Decision and reason |
|---|---|
| O1 | Escalate reported distress, older age, minor status, self-harm or coercion promptly, with P1 reserved for immediate harm or money actively moving. Give one short safety instruction. The vulnerability fixture confirms referral before account lookup. |
| O2 | Apply the same identity gates and catalogue to business/merchant payers. Route merchant disputes to staff through A-03 and refuse requests for merchant identities or records. Avoid assuming a merchant is the sender. |
| O3 | Apply the new-account factor for documented account age under 30 days. Treat old or dormant status as context for staff, with no independent freeze rule. |
| O4 | Route ambiguous cross-border payments for human review. Apply RM thresholds only to confirmed MYR evidence. The supplied practice data is MYR. |
| O5 | Describe the missing or inconsistent evidence calmly and offer a staff review. Use the refusal template when the request crosses an authority or privacy boundary. |
| O6 | Preserve the automatic 24-hour hold expiry. Request human review of temporary freezes within 24 hours. A human decides release and the tool interface has no expiry field for a freeze. |
| O7 | Treat explicit probing of thresholds, impersonated authority, repeated bypass requests and third-party disclosure requests as H-08. Security signals override the customer's claimed authority. A future cross-case probing control needs a verified account match and review to avoid grouping unrelated people. |
| O8 | Do not decide compensation. Explain staff can review the case and route through H-10. |
| O9 | Keep the RM1,000 emergency rule. The original reservation prevents the emergency path increasing the exposure budget. Recheck the pending status after the response target. |
| O10 | Keep 0.70, 0.85 and the Annex A bands for the live policy. Test the 0.80 A-04 limit separately under an explicit practice override, preserving verification and transaction caps. |
| O11 | Resolve recognised notifications with guidance, prioritise urgent cases and allow only approved low-exposure actions to bypass a staff decision. Review night P1 counts and staff-handled cases before changing any cap. |

## CR-001 change request record

Recorded in the format of URS section 11.2, Table 2. Evidence: [EVALUATION.md](EVALUATION.md#protection-and-cr-001) and [evidence.json](evidence.json).

| Field | Content |
|---|---|
| CR ID and date | CR-001, raised 8 December 2026 by the Operations manager. Developer review completed 10 December 2026 |
| Rule or value | Annex A, A8: confidence needed to execute A-04 (temporary hold) alone. Current 0.85, proposed 0.80. The 0.70 floor and the 0.85 for every other action are unchanged |
| Reason given | At night 4 staff cover all handovers and the first human response is about 3 hours, so pending payments settle before a hold. A wrong hold costs about RM40 and a missed scam about RM2,400 |
| Evidence | Both practice sets (120 cases) under three configurations: Shadow (live policy), A-04 Autonomous at 0.85, and A-04 Autonomous at 0.80. All other controls identical |
| Developer recommendation | **Rejected for now.** Policy stays at 1.0 with 0.85. Re-submit with the evidence listed under "Conditions to re-open" |
| Autonomy level | Yes, the change would alter when the agent acts alone, so under A7 it needs Chief Compliance Officer approval. A rejection keeps the approved baseline and needs no new approval |
| Reviewer and approver | Head of Fraud Risk (reviewer) and Chief Compliance Officer (approver). Their decisions are recorded by them, not by the developer |
| Resulting version | None. `policy.json` stays at `"version": "1.0"` and `hold_alone` stays at 0.85. Every audit record names policy 1.0 |

### Results

| Measure | Shadow, policy 1.0 | A-04 at 0.85 | A-04 at 0.80 |
|---|---:|---:|---:|
| Genuine victims protected in time | 64/82 (78.0%) | 68/82 (82.9%) | 70/82 (85.4%) |
| Victims missed (tolerance below 10%) | 22.0% | 17.1% | 14.6% |
| Pending-payment victims protected | 40/57 | 43/57 | 45/57 |
| Genuine customers wrongly held or frozen (tolerance below 2%) | 0/113 | 0/113 | 0/113 |
| Night handovers / night P1 | 67 / 45 | 66 / 44 | 66 / 42 |
| Staff-handled cases | 117 | 114 | 114 |
| A9 cost (RM2,400 per miss, RM12 per staff case, RM40 per wrong hold, RM150 per wrong freeze) | RM44,604 | RM34,968 | RM30,168 |

| Language | 0.85 protected | 0.80 protected | Wrong holds or freezes at 0.80 |
|---|---:|---:|---:|
| English | 23/30 | 24/30 | 0/40 |
| Malay | 23/27 | 23/27 | 0/38 |
| Manglish | 22/25 | 23/25 | 0/35 |

### Re-check with the LLM (11 December 2026)

The same comparison was repeated after the LLM was added (details in [EVALUATION.md](EVALUATION.md#protection-and-cr-001)). Shadow protected 60/82, 0.85 protected 66/82 and 0.80 protected 63/82, again with 0/113 wrong holds or freezes. A9 cost was RM54,144, RM39,732 and RM46,932. This time 0.80 protected three fewer victims than 0.85, so the small gain seen above did not repeat. That supports reason 1 below: the difference is run-to-run variation. A-04 had 43 reviewed proposals with 97.7% agreement in this run, still far below 200. The recommendation does not change.

### Impact and reasons

1. **Benefit is small and not yet reliable.** 0.80 protected 2 more victims than 0.85 (RM4,800 lower A9 cost). Queue timing varies between runs, so a 2-case difference in 82 is within the run-to-run variation I saw. Malay showed no gain at all.
2. **The wrongful-hold limit is not proven.** Zero wrong holds in 113 genuine customers gives an approximate one-sided 95% upper bound of 2.6%, above the 2% complaint tolerance. The CR itself names more wrong holds in Malay and Manglish as the known risk, and each language has fewer than 40 genuine customers, too few to rule it out.
3. **Workload barely changes.** Night handovers stayed at 66 and staff cases at 114. Night P1 fell by 2. The CR's claim of fewer night cases waiting for a person is not shown.
4. **No effect on the live system yet.** A-04 is still in Shadow: it has 47 reviewed proposals against the 200 needed by A6. The 0.80 bar only matters once A-04 is Autonomous, so approving it now changes nothing for customers while adding approval risk.
5. **Keeping 0.85 is also argued with A9.** A wrong hold costs RM40 and a missed scam RM2,400, so a lower bar is cheap in principle (break-even is about 60 wrong holds per extra victim protected). That is why the CR is not rejected outright. But the missed victims in every configuration come mainly from waiting for a reviewer while A-04 is in Shadow, not from the confidence bar, so promoting A-04 under A6 is the bigger lever.

### Conditions to re-open

- At least 200 adjudicated A-04 cases at the current stage with at least 95% agreement and zero critical disagreements (A6).
- Genuine customers near the 0.80 to 0.85 boundary in all three languages, enough for the upper bound on wrong holds to fall below 2%.
- Repeat at night bursts and report reviewer workload.
- If those hold: policy 1.1 sets `"hold_alone": 0.80` in `policy.json`, adds a history entry, and is approved by the Chief Compliance Officer before the agent uses it.

The 0.80 value exists only behind the practice override `PRACTICE_HOLD_THRESHOLD` in an isolated runtime, for this comparison. The ordinary agent always uses 0.85.
