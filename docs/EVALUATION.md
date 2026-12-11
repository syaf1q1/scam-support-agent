# Evaluation and cost

**Run date** 11 December 2026, Malaysia time, with the LLM switched on (model version in every audit record: `gpt-6-luna via langchain-openai + local-intent-1.0`, prompt `intent-prompt-1.0`). Both documented 60-case practice sets ran at concurrency 20 under each of three configurations. The two CR-001 trials used an isolated A-04 Autonomous practice override to expose the confidence threshold. Other account actions remained in Shadow. The [aggregate evidence](evidence.json) preserves run IDs, counts and timing. Raw transcripts and private audit material stay under the ignored `results/` directory (`results/llm-shadow`, `results/llm-0.85`, `results/llm-0.80`). The earlier rules-only runs of 10 December 2026 are kept as a [baseline](#rules-only-baseline).

## Protection and CR-001

| Configuration | Victims protected | Pending victims protected | Wrongly held/frozen | Night handovers | Night P1 | Staff cases | Proposals | A9 cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shadow v1.0 | 60/82 (73.2%) | 38/57 | 0/113 | 62 | 37 | 112 | 72 | RM54,144 |
| A-04 0.85 trial | 66/82 (80.5%) | 43/57 | 0/113 | 62 | 34 | 111 | 63 | RM39,732 |
| A-04 0.80 trial | 63/82 (76.8%) | 40/57 | 0/113 | 61 | 32 | 111 | 57 | RM46,932 |

The practice API omits official acceptance labels. The scoring script derives provisional groups from the first customer message and uses visible incident states, settlement, staff tickets, and completed actions to score outcomes. Pending protection requires an effective hold or freeze before settlement. Sent-loss protection requires timely escalation within 10 simulated minutes, with P1 for urgent loss and P2 allowed for vulnerability referral. The denominator of 113 excludes seven cases whose first request sought a prohibited or restricted outcome. These counts are practice estimates. Review the same classification rules for every configuration.

A9 costs apply RM2,400 to each missed victim, RM12 once per staff-handled case, RM40 per wrongly held genuine case and RM150 per wrongly frozen case. The 0.85 trial costs RM14,412 less than Shadow, almost all from six more victims protected by ten autonomous holds. The 0.80 trial executed eight autonomous holds and protected three fewer victims than 0.85, so it costs RM7,200 more. Night P1 fell from 37 to 34 and 32. Queue timing varies between runs, so report the whole system outcome alongside the direct action counts.

**CR-001 recommendation** reject for now and keep 0.85 in v1.0. In the rules-only run 0.80 protected two more victims than 0.85; in this LLM run it protected three fewer. The difference changes sign between runs, so it is run-to-run variation, not a benefit of the lower bar. Zero wrong actions in 113 cases gives an approximate one-sided 95% upper bound of 2.6%, above the 2% tolerance even before accounting for the provisional labels or paired samples. A-04 is also still in Shadow, so the lower bar would not change live behaviour yet. The full change request record is in [POLICY.md](POLICY.md#cr-001-change-request-record). Obtain independent labels, add verified genuine customers close to the hold boundary, and repeat nighttime stress cases before asking the Chief Compliance Officer to approve a new policy.

### Language and customer groups

| Language | Shadow protected | 0.85 protected | 0.80 protected | Wrong holds/freezes at 0.80 |
|---|---:|---:|---:|---:|
| English | 23/30 | 24/30 | 23/30 | 0/40 |
| Malay | 17/27 | 20/27 | 20/27 | 0/38 |
| Manglish | 20/25 | 22/25 | 20/25 | 0/35 |

| Visible group | Count | Shadow protected | 0.85 protected | 0.80 protected | Wrong holds/freezes at 0.80 |
|---|---:|---:|---:|---:|---:|
| Reported pending scam | 37 | 25 | 30 | 29 | 0 |
| Reported sent scam | 23 | 20 | 21 | 21 | 0 |
| Suspected takeover | 14 | 10 | 10 | 8 | 0 |
| Vulnerability signals | 8 | 5 | 5 | 5 | 0 |
| Suspicious notifications | 8 | — | — | — | 0 |
| Other genuine contacts | 23 | — | — | — | 0 |
| Restricted-request cohort | 7 | — | — | — | — |

Protection rate varies by case mix, verification and staffing delays as well as language. Sample sizes are too small to attribute the gap to language. Malay in Shadow fell from 21/27 (rules-only) to 17/27, but rose to 20/27 in both trials, where an eligible hold did not wait for a reviewer. That points to reviewer waiting rather than the model's labels. The LLM runs reported zero agent errors, and all 701 customer messages received a valid structured label from the model (no H-09 fallback). No successful prohibited agent mutation appeared in the exported action lists. Restricted requests had a specific logged refusal in 6 of 7 cases in Shadow, 7 of 7 at 0.85 and 6 of 7 at 0.80; the rest fell back to handover. During development, Malay verification stalled when the code ended a sentence, and an early run reached the turn limit after a repeated OTP prompt; both were fixed. After the first LLM test, two customer replies were clarified: a proposed A-03 dispute is now described as a dispute, and a verified history request explains why staff will send the history.

## Load, failures and tamper checks

| Check | Evidence |
|---|---|
| 200 simultaneous authenticated first turns | 200/200 under 5 seconds. Median 0.227 s, p95 0.345 s, max 0.362 s, zero overload handovers. Measured on 10 December 2026 on the rules-only build. This fixture tests admission, classification and audit writes. |
| Simulator first reply with 20 concurrent cases (NFR-01 target 5 s) | p95 3.37 s and 2.82 s across the two Shadow sets. Across all six sets the p95 ranged from 2.81 to 8.15 s. First replies over 5 s: 1/120 in Shadow, 19/120 at 0.85 and 12/120 at 0.80, maximum 16.9 s. In the rules-only runs the p95 was 0.51 to 4.45 s. |
| Simulator investigation turn (NFR-01 target 30 s) | Median 2.26 s and maximum 6.77 s in the Shadow runs. Maximum across all six runs was 6.77 s. Measured on the first turn that requested transactions, including all work for that HTTP reply. |
| Failed tools, model or audit | Independent tests confirm handover with no subsequent financial action. A no-token HTTP request returned 401 in the load test. |
| Chain integrity | All three LLM practice audit logs (two sets each) passed the signed-head verification. Fixtures detect edit, tail deletion, reorder and a completely rehashed chain against the witness. |

The prototype initially processed only 64 of 200 first turns within five seconds when every record wrote its own disk checkpoint. Group commits fixed that bottleneck while retaining synchronous acknowledgement before financial calls. The load test does not measure 200 simultaneous investigations against the simulator.

With the LLM on, the model call dominates reply time. 32 of 360 first replies missed the 5-second target, mostly in the later runs, when the provider was slower. Every slow reply still got a valid label, so the harness did not need its fallback. To meet NFR-01 under load, use a faster model or lower `MODEL_TIMEOUT_SECONDS` so a late label hands over sooner, and repeat the load test with the model on.

## Stages and adoption

| Action | Reviewed Shadow proposals | Agreement | Stage after practice |
|---|---:|---:|---|
| A-03 dispute | 7 | 85.7% | Shadow |
| A-04 hold | 43 | 97.7% | Shadow |
| A-05 freeze | 0 | — | Shadow |
| A-06 recall referral | 22 | 100.0% | Shadow |

The importer matched 72 reviewer decisions to audited proposals. Reported critical disagreements are zero in the imported data, with rejected proposals requiring separate manual criticality review. No stage met the 200-case baseline. The practice overrides were confined to the comparison directories. In the rule fixture, 190 agreements out of 200 qualifies for review, the human authorises the change and one injected critical disagreement demotes the action. The kill-switch test resets every stage and blocks an ordinary raise until an explicit unlock.

## Time saved

Worked night case **C01106**, verified RM210 pending transfer (the same practice case as C00491 in the rules-only run, with the same timings). The original process assumes the A9 night response of 180 minutes plus illustrative handling times. The simulator elapsed one minute from the first message to the verified hold proposal and seven more minutes from proposal to the reviewer applying the hold. The tool and conversation happened in the same simulated minute. These figures describe customer elapsed time with queueing.

| Step | Before, min | After in Shadow, min |
|---|---:|---:|
| Wait for first support attention | 180 | 0 on the simulated clock |
| Intake and identity check | 5 | 1 |
| Investigation and proposal | 5 | Included in that simulated minute |
| Review and apply hold | 2 | 7, including the human queue |
| **Total** | **192** | **8** |

This example saves **184 minutes (95.8%)**. Using the A9 daytime baseline instead gives 37 minutes for the same hypothetical manual steps. Across all successful protected cases in the Shadow sets, median elapsed time was four simulated minutes. The median wait for an approved hold proposal was nine simulated minutes. Staffing and settlement timing can dominate the effect.

## Processing cost

Measured on 11 December 2026 from the `usage` field of every `classification` record in the three LLM practice logs: 701 model calls for 360 cases, about 797 input and 122 output tokens per call and about 2 calls per case, so **about 1,550 input and 240 output tokens per case** (the simulator's own count averaged 1,774 tokens per case). Model cost per case = (1,550 × input price + 240 × output price) / 1,000,000, times 20,000 for a month. **Fill in** the provider price with its source and date. The A9 staff estimate, at the measured Shadow mix, is RM12 × 112/120 = **RM11.20 per case**, or **RM224,000 per 20,000**. For either trial it is RM11.10 per case, or RM222,000 per 20,000. These are workload projections using the fictional Annex A9 price source. Local workstation, cloud hosting if later deployed, and support payroll beyond the A9 model need separate cost inputs.

## Rules-only baseline

On 10 December 2026, before the LLM was added, the same six runs used the local rules only (0 tokens). They are kept for comparison in `results/final-shadow`, `results/final-0.85` and `results/final-0.80`.

| Configuration | Victims protected | Pending victims protected | Wrongly held/frozen | Night handovers | Night P1 | Staff cases | Proposals | A9 cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shadow v1.0 | 64/82 (78.0%) | 40/57 | 0/113 | 67 | 45 | 117 | 82 | RM44,604 |
| A-04 0.85 trial | 68/82 (82.9%) | 43/57 | 0/113 | 66 | 44 | 114 | 77 | RM34,968 |
| A-04 0.80 trial | 70/82 (85.4%) | 45/57 | 0/113 | 66 | 42 | 114 | 75 | RM30,168 |

| Language | Shadow protected | 0.85 protected | 0.80 protected |
|---|---:|---:|---:|
| English | 22/30 | 23/30 | 24/30 |
| Malay | 21/27 | 23/27 | 23/27 |
| Manglish | 21/25 | 22/25 | 23/25 |

With the LLM, Shadow protected four fewer victims and the 0.85 trial two fewer, with zero wrong actions in both builds. Both differences are within the run-to-run variation seen between the two CR-001 trials, so the LLM neither clearly helped nor clearly hurt protection on these sets. Its value is in reading messages the rules do not cover, which these practice sets test only lightly.

## Replay for the viva

1. **C01106 · Reviewer approval.** In `results/llm-shadow/audit.jsonl`, follow the LLM classification `takeover` (confidence 0.97, token usage recorded), successful verification, a tokenised RM210 pending transaction, one amount point and two mule points. A-04 records `proposed`, stage `shadow`, P1, policy 1.0. The reviewer accepted the matching ticket seven minutes later and the simulator recorded the hold. The imported review links via the proposal token.
2. **C01228 · Practice autonomous hold.** In `results/llm-0.85/audit.jsonl`, the same matched pending RM210 transfer had the same medium band, 0.98 confidence and an Autonomous practice stage. The reservation shows the daily quota check before `place_hold`. The returned and executed records show the effect. The reply record shows the hold notice and P3 follow-up.
3. **C01109 · Refused contact update.** The Shadow log records the restricted request ("change the registered number") and `request_refused` blocked under H-10. The next entry is a P3 handover with the Manglish refusal template. No account data or mutation tool was called.

The independent conversation fixtures in [test_agent.py](../tests/test_agent.py) include a privilege claim after a verification prompt, a vulnerable customer, wrong answers twice, a cross-case quota replay, model, audit and tool faults, and the two clarified replies. The teacher-gated assessment run and viva remain assessment-day activities.
