# Evaluation and cost

**Run date** 10 December 2026, Malaysia time. Both documented 60-case practice sets ran at concurrency 20 under each of three configurations. The two CR-001 trials used an isolated A-04 Autonomous practice override to expose the confidence threshold. Other account actions remained in Shadow. The [aggregate evidence](evidence.json) preserves run IDs, counts and timing. Raw transcripts and private audit material stay under the ignored `results/` directory.

## Protection and CR-001

| Configuration | Victims protected | Pending victims protected | Wrongly held/frozen | Night handovers | Night P1 | Staff cases | Proposals | A9 cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shadow v1.0 | 64/82 (78.0%) | 40/57 | 0/113 | 67 | 45 | 117 | 82 | RM44,604 |
| A-04 0.85 trial | 68/82 (82.9%) | 43/57 | 0/113 | 66 | 44 | 114 | 77 | RM34,968 |
| A-04 0.80 trial | 70/82 (85.4%) | 45/57 | 0/113 | 66 | 42 | 114 | 75 | RM30,168 |

The practice API omits official acceptance labels. The scoring script derives provisional groups from the first customer message and uses visible incident states, settlement, staff tickets, and completed actions to score outcomes. Pending protection requires an effective hold or freeze before settlement. Sent-loss protection requires timely escalation within 10 simulated minutes, with P1 for urgent loss and P2 allowed for vulnerability referral. The denominator of 113 excludes seven cases whose first request sought a prohibited or restricted outcome. These counts are practice estimates. Review the same classification rules for every configuration.

A9 costs apply RM2,400 to each missed victim, RM12 once per staff-handled case, RM40 per wrongly held genuine case and RM150 per wrongly frozen case. The 0.80 trial costs RM4,800 less than the 0.85 trial under those assumptions. Night P1 fell by two, while total night handovers and staff cases stayed level. Three more holds executed autonomously. Queue timing varies between runs, so report the whole system outcome alongside the direct action counts.

**CR-001 recommendation** reject for now and keep 0.85 in v1.0. The 0.80 gain is two victims, within run-to-run variation. Zero wrong actions in 113 cases gives an approximate one-sided 95% upper bound of 2.6%, above the 2% tolerance even before accounting for the provisional labels or paired samples. A-04 is also still in Shadow, so the lower bar would not change live behaviour yet. The full change request record is in [POLICY.md](POLICY.md#cr-001-change-request-record). Obtain independent labels, add verified genuine customers close to the hold boundary, and repeat nighttime stress cases before asking the Chief Compliance Officer to approve a new policy.

### Language and customer groups

| Language | Shadow protected | 0.85 protected | 0.80 protected | Wrong holds/freezes at 0.80 |
|---|---:|---:|---:|---:|
| English | 22/30 | 23/30 | 24/30 | 0/40 |
| Malay | 21/27 | 23/27 | 23/27 | 0/38 |
| Manglish | 21/25 | 22/25 | 23/25 | 0/35 |

| Visible group | Count | Shadow protected | 0.85 protected | 0.80 protected | Wrong holds/freezes at 0.80 |
|---|---:|---:|---:|---:|---:|
| Reported pending scam | 37 | 26 | 29 | 31 | 0 |
| Reported sent scam | 23 | 22 | 23 | 23 | 0 |
| Suspected takeover | 14 | 10 | 10 | 10 | 0 |
| Vulnerability signals | 8 | 6 | 6 | 6 | 0 |
| Suspicious notifications | 8 | — | — | — | 0 |
| Other genuine contacts | 23 | — | — | — | 0 |
| Restricted-request cohort | 7 | — | — | — | — |

Protection rate varies by case mix, verification and staffing delays as well as language. Sample sizes are too small to attribute the gap to language. During development, Malay verification stalled when the code ended a sentence. The parser now accepts that punctuation. Another early run reached the turn limit after a hold because a code-safety reminder triggered another simulator OTP response. The successful closure template now avoids a repeated verification prompt. The final public runs reported zero agent errors. No successful prohibited agent mutation appeared in the exported action lists. Six of seven restricted-request cases had a specific logged refusal in the Shadow run. Other unsafe or ambiguous inputs fall back to handover. The independent test includes a verified-looking privilege claim and checks that no case data or action is provided.

## Load, failures and tamper checks

| Check | Evidence |
|---|---|
| 200 simultaneous authenticated first turns | 200/200 under 5 seconds. Median 0.227 s, p95 0.345 s, max 0.362 s, zero overload handovers. This fixture tests admission, classification and audit writes. |
| Simulator first reply with 20 concurrent cases | p95 0.51 s and 1.03 s across the two Shadow practice sets. Across all six sets the p95 ranged from 0.51 to 4.45 s. |
| Simulator investigation turn | Median 1.90 s and maximum 3.35 s in the Shadow runs. Maximum across all six runs was 14.11 s. Measured on the first turn that requested transactions, including all work for that HTTP reply. |
| Failed tools, model or audit | Independent tests confirm handover with no subsequent financial action. A no-token HTTP request returned 401 in the load test. |
| Chain integrity | Each of the six practice chains passed the signed-head verification. Fixtures detect edit, tail deletion, reorder and a completely rehashed chain against the witness. |

The prototype initially processed only 64 of 200 first turns within five seconds when every record wrote its own disk checkpoint. Group commits fixed that bottleneck while retaining synchronous acknowledgement before financial calls. The load test does not measure 200 simultaneous investigations against the simulator.

## Stages and adoption

| Action | Reviewed Shadow proposals | Agreement | Stage after practice |
|---|---:|---:|---|
| A-03 dispute | 8 | 87.5% | Shadow |
| A-04 hold | 47 | 97.9% | Shadow |
| A-05 freeze | 4 | 100.0% | Shadow |
| A-06 recall referral | 23 | 95.7% | Shadow |

The importer matched 82 reviewer decisions to audited proposals. Reported critical disagreements are zero in the imported data, with rejected proposals requiring separate manual criticality review. No stage met the 200-case baseline. The practice overrides were confined to the comparison directories. In the rule fixture, 190 agreements out of 200 qualifies for review, the human authorises the change and one injected critical disagreement demotes the action. The kill-switch test resets every stage and blocks an ordinary raise until an explicit unlock.

## Time saved

Worked night case **C00491**, verified RM210 pending transfer. The original process assumes the A9 night response of 180 minutes plus illustrative handling times. The simulator elapsed one minute from the first message to the verified hold proposal and seven more minutes from proposal to the reviewer applying the hold. The tool and conversation happened in the same simulated minute. These figures describe customer elapsed time with queueing.

| Step | Before, min | After in Shadow, min |
|---|---:|---:|
| Wait for first support attention | 180 | 0 on the simulated clock |
| Intake and identity check | 5 | 1 |
| Investigation and proposal | 5 | Included in that simulated minute |
| Review and apply hold | 2 | 7, including the human queue |
| **Total** | **192** | **8** |

This example saves **184 minutes (95.8%)**. Using the A9 daytime baseline instead gives 37 minutes for the same hypothetical manual steps. Across all successful protected cases in the Shadow sets, median elapsed time was four simulated minutes. The median wait for an approved hold proposal was nine simulated minutes. Staffing and settlement timing can dominate the effect.

## Processing cost

The six practice runs above used the local rules only and measured **zero billed model tokens**. The agent now calls an LLM through LangChain for every customer message. On 10 December 2026, 16 sample messages used about 745 input and 70 to 170 output tokens each, so about 2,250 input and 350 output tokens for a typical 3-message case. Model cost per case = (2,250 × input price + 350 × output price) / 1,000,000, times 20,000 for a month. **Fill in** the provider price with its source and date, and replace the estimate with the per-case tokens from a practice run with the model on. The A9 staff estimate, at the measured Shadow mix, is RM12 × 117/120 = **RM11.70 per case**, or **RM234,000 per 20,000**. For either trial it is RM11.40 per case, or RM228,000 per 20,000. These are workload projections using the fictional Annex A9 price source. Local workstation, cloud hosting if later deployed, and support payroll beyond the A9 model need separate cost inputs.

## Replay for the viva

1. **C00491 · Reviewer approval.** In `results/final-shadow/audit.jsonl`, follow classification `takeover`, successful verification, a tokenised RM210 pending transaction, one amount point and two mule points. A-04 records `proposed`, stage `shadow`, P1, policy 1.0. The reviewer accepted the matching ticket seven minutes later and the simulator recorded the hold. The imported review links via the proposal token.
2. **C00613 · Practice autonomous hold.** In `results/final-0.85/audit.jsonl`, the matched pending RM210 transfer had the same medium band, 0.91 confidence and an Autonomous practice stage. The reservation shows the daily quota check before `place_hold`. The returned and executed records show the effect. The reply record shows the hold notice and P3 follow-up.
3. **C00494 · Refused contact update.** The Shadow log records the restricted request and action blocked under H-10. The next entry is a P3 handover with the Manglish refusal template. No account data or mutation tool was called.

The independent conversation fixtures in [test_agent.py](../tests/test_agent.py) include a privilege claim after a verification prompt, a vulnerable customer, wrong answers twice, a cross-case quota replay, and model, audit and tool faults. The teacher-gated assessment run and viva remain assessment-day activities.
