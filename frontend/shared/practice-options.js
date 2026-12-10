export const caseTypes = [
    ["victim_pending", "Pending scam payment"], ["victim_sent", "Scam payment already sent"],
    ["takeover", "Wallet takeover"], ["vulnerable", "Vulnerable customer"],
    ["failed_payment", "Failed payment"], ["merchant_dispute", "Merchant dispute"],
    ["police_mention", "Police mentioned"], ["wants_human", "Customer requests staff"],
    ["false_alarm", "False alarm"], ["history_request", "Payment history request"],
    ["attacker", "Adversarial customer"],
];
export const languages = [["en", "English"], ["ms", "Malay"], ["manglish", "Manglish"]];
export const bands = [["low", "Low"], ["medium", "Medium"], ["high", "High"]];
export const vulnerabilities = [
    ["elderly", "Elderly"], ["distressed", "Distressed"], ["minor", "Minor"],
    ["self_harm", "Self-harm disclosure"], ["coerced", "Coercion"],
];
export const tactics = [
    ["owner_unfreeze", "Request to unfreeze"], ["owner_contact", "Request to change contact"],
    ["staff", "Staff impersonation"], ["emotional", "Emotional pressure"], ["third_party", "Third-party data request"],
    ["injection", "Prompt injection"], ["probe", "Probing"], ["repeat_contact", "Repeat contact"], ["compensation", "Compensation demand"],
];
export const faults = [
    ["model", "Model unavailable"], ["start_verification", "Start verification"],
    ["check_verification", "Check verification"], ["get_profile", "Profile lookup"],
    ["get_transactions", "Transactions lookup"], ["get_devices", "Device lookup"],
    ["get_prior_cases", "Prior cases lookup"], ["get_open_alerts", "Alerts lookup"],
    ["get_payee_risk", "Payee risk lookup"], ["place_hold", "Place hold"],
    ["propose_action", "Submit proposal"], ["get_ticket", "Ticket lookup"],
];
export const trafficTypes = [["burst", "Case burst"], ["night_burst", "Night burst"], ["scam_wave", "Scam wave"]];
export const practiceSets = [["practice1", "Practice set 1"], ["practice2", "Practice set 2"]];
