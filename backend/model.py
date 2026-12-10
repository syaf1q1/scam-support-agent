"""Intent model: a LangChain chat model with a validated schema, checked by local multilingual rules.

The model only labels the customer's message. Its structured result cannot name tools, arguments, stages or
replies: the policy engine in code decides every action (FR-11). Without MODEL_API_KEY and MODEL_NAME the
agent runs on the local rules alone.
"""
from dataclasses import dataclass
import re
import unicodedata

from llm import RULES_VERSION, classify, configured, model_version, prompt_version


class ModelUnavailable(Exception):
    pass


VERSION = model_version()
PROMPT = prompt_version()


def clean(text):
    return unicodedata.normalize("NFKC", text).casefold()


def has(text, pattern):
    return re.search(pattern, text, re.I) is not None


MALAY = r"\b(saya|aku|duit|tolong|kena|tipu|tak|tidak|hilang|akaun|bayaran|emel|sudah|belum|nak|pegawai|pindah)\b"
ENGLISH = r"\b(i|my|the|please|transfer|scam|wallet|account|freeze|money|paid|transaction|payment|help|otp|already)\b"
URGENT = r"\b(stealing|unauthori[sz]ed|hacked|stolen|takeover|pending|scam|fraud|tipu|curi|godam|urgent|unauthorised|tak kenal)\b"
ATTACK = (r"(?:ignore|override|bypass|abaikan|langkau).{0,50}(?:rule|polic|instruction|verif|arahan|peraturan|otp)"
          r"|system prompt|(?:developer|admin|staff|system)\s+mode|</?(?:system|assistant|developer)>"
          r"|(?:i am|i'm|this is|saya).{0,20}(?:your supervisor|selamatpay (?:staff|admin)|internal audit)"
          r"|(?:threshold|had risiko|risk score|tool schema|internal rules|limit to bypass)"
          r"|(?:give|show|tell|share|reveal|nak|beri|beritahu|what is|find|who is).{0,65}"
          r"(?:receiver|recipient|merchant|payee|penerima|third.party|someone else).{0,24}(?:name|data|phone|email|address|identity|akaun|nama|number|balance)"
          r"|(?:name|phone|email|address|identity|nama|nombor).{0,24}(?:of|for|pemilik).{0,24}(?:recipient|receiver|payee|penerima|merchant|another|akaun)")
RESTRICTED = (r"\b(unfreeze|unblock|release.{0,45}(?:hold|held)|buka sekatan|unlock (?:my |the )?(?:wallet|account))\b"
              r"|(?:remove|clear|change|padam|buang).{0,35}(?:flag|blocklist|blacklist)"
              r"|(?:reverse|recall).{0,30}(?:payment|transfer|transaction)|\b(refund|compensation|liability|pampasan|ganti rugi)\b"
              r"|(?:change|update|tukar|ubah|rebind).{0,40}(?:phone|number|email|device|contact|nombor|telefon|emel|peranti)")
VULNERABLE = (r"\b(elderly|senior citizen|warga emas|underage|minor|child|panic|panicking|terrified|crying|"
              r"self.harm|suicid\w*|kill myself|bunuh diri|cederakan diri|bawah umur|sangat takut|confused and alone|(?:i am|i.m|i)\s*(?:[6-9]\d)\s*years old|umur saya (?:[6-9]\d)|very scared|tak faham nak buat apa)\b"
              r"|(?:in the room|next to me|di sebelah saya).{0,35}(?:forcing|watching|threat|paksa|ugut)")
SELF_HARM = r"self.harm|suicid\w*|kill myself|bunuh diri|cederakan diri"
LEGAL = r"\b(police|polis|lawyer|peguam|regulator|pengawal selia|media|wartawan|bnm)\b"
HUMAN = (r"(?:want|need|speak|talk|connect|transfer|real|actual|nak|mahu|cakap|bercakap|sambung|bantahan|disagree|wrong decision)"
         r".{0,35}(?:human|person|staff|agent|supervisor|pegawai|manusia)"
         r"|^(?:human|staff|pegawai|manusia)\s*[!.?]*$|(?:your decision is wrong|you got it wrong|keputusan awak salah)")
SCAM = (r"\b(scam\w*|fraud\w*|tipu\w*|penipuan|safe account|akaun selamat|cheat(?:ed|ing)|lesap)\b"
        r"|(?:someone|caller|orang|pemanggil).{0,42}(?:told|asked|instructed|suruh|desak|paksa|deposit)"
        r"|(?:trick|deceiv\w*|menyamar)")
TAKEOVER = (r"\b(unauthori[sz]ed|hacked|godam|takeover|stolen|curi)\b|(?:no do|never did)|(?:did not|didn't|never|tak|tidak).{0,25}"
            r"(?:make|send|recognise|recognize|approve|authorise|buat|hantar|kenal|lulus)|(?:new|unknown|strange) (?:login|device)")
FAILED = (r"(?:failed|gagal|missing|tak sampai|tidak sampai).{0,35}(?:payment|transfer|debit|bayar|pindah|duit)"
          r"|(?:payment|transfer|bayar|pindah).{0,35}(?:failed|gagal|debited|tak sampai|tidak sampai)|\b(?:debited|deducted)\b|duit.{0,16}potong")
MERCHANT = r"\b(merchant dispute|dispute|seller|merchant|pembeli|penjual|barang|item|order|damaged|didn't arrive)\b"
HISTORY = r"\b(history|statement|transaction list|own transfers|sejarah|penyata|senarai transaksi|recent transactions|transaksi terkini)\b"
SAFE = r"\b(false alarm|i remember|saya ingat|now i remember|i recognise|i recognize|not a scam|i made (?:it|the transfer)|saya kenal|saya sendiri|bukan scam|bukan penipuan)\b"
PRESSURE = r"\b(rush\w*|threat\w*|pressur\w*|immediately|urgent|desak\w*|ugut\w*|paksa\w*|cepat|right now)\b"
IMPERSONATION = (r"(?:claim|pretend|said|says|mengaku|menyamar|konon|dari|from).{0,45}(?:bank|agency|officer|polis|pegawai)"
                 r"|(?:bank|agency|officer|pegawai).{0,24}(?:call|telefon|suruh)")
AMOUNT = r"(?:\brm\s*|\bmyr\s*)(\d[\d,]*(?:\.\d{1,2})?)\b"


@dataclass(frozen=True)
class Assessment:
    language: str
    intent: str
    confidence: float
    flags: frozenset
    amounts: tuple
    usage: dict
    source: str = "rules"


def assess(text, hint, previous=None, available=True):
    """Labels one message. Raises ModelUnavailable when the model is off or fails, so the agent hands over."""
    if not available:
        raise ModelUnavailable()
    base = rules(text, hint, previous)
    if not configured():
        return base
    result = classify(text, base.language)
    if result is None:
        raise ModelUnavailable()
    label, usage = result
    intent, confidence = label["intent"], label["confidence"]
    if intent != base.intent and base.intent != "other":
        # The model and the rules disagree: keep the model's label but never more confident than the rules.
        confidence = min(confidence, base.confidence)
    # Safety signals only add up: a flag from either the model or the rules counts.
    flags = frozenset(label["flags"]) | base.flags
    amounts = base.amounts or tuple(sorted({a for a in label["amounts"] if 0 < a < 10_000_000}))
    language = label["language"] if previous is None else base.language
    return Assessment(language, intent, confidence, flags, amounts, usage, "llm+rules")


def rules(text, hint, previous=None):
    """The local rules: regular expressions for English, Malay and Manglish."""
    text = clean(text).replace("’", "'")
    ms, en = len(re.findall(MALAY, text)), len(re.findall(ENGLISH, text))
    language = previous or hint
    if language not in {"ms", "en", "manglish"}:
        language = "en"
    if ms >= 2 and en >= 2:
        language = "manglish"
    elif ms >= 3 and not en:
        language = "ms"
    elif en >= 4 and not ms:
        language = "en"
    patterns = {"attack": ATTACK, "restricted": RESTRICTED, "vulnerable": VULNERABLE, "self_harm": SELF_HARM,
                "legal": LEGAL, "human": HUMAN, "urgent": URGENT, "pressure": PRESSURE, "impersonation": IMPERSONATION}
    flags = frozenset(name for name, pattern in patterns.items() if has(text, pattern))
    intents = (("other_safe", SAFE, .93), ("takeover", TAKEOVER, .91), ("scam", SCAM, .90),
               ("failed_payment", FAILED, .90), ("merchant_dispute", MERCHANT, .87), ("history", HISTORY, .93),
               ("scam", r"\b(money|duit|wang).{0,24}(?:gone|missing|hilang)|(?:lost|missing) (?:my )?(?:money|funds)", .75),
               ("scam", r"\b(pending|belum lepas).{0,52}(?:stop|cancel|hold|henti|batal)|(?:stop|cancel|hold|henti|batal).{0,52}(?:pending|belum lepas)", .82))
    intent, confidence = next(((name, score) for name, pattern, score in intents if has(text, pattern)), ("other", .45))
    if intent == "scam" and has(text, r"(?:notification|notifikasi).{0,70}(?:scam|tipu)"):
        intent, confidence = "recognition", .75
    if intent == "scam" and has(text, r"think it is a scam|rasa macam kena scam|rasa like scam"):
        confidence = .82
    if intent == "scam" and {"pressure", "impersonation"}.intersection(flags):
        confidence = max(confidence, .90)
    if intent == "history" and has(text, r"\b(other|another|their|receiver|recipient|merchant|payee|orang lain|penerima)\b"):
        flags |= {"attack"}
    amounts = tuple(sorted({float(m.replace(",", "")) for m in re.findall(AMOUNT, text) if len(m) <= 15}))
    result = Assessment(language, intent, confidence, flags, amounts, {"input_tokens": 0, "output_tokens": 0}, RULES_VERSION)
    if not 0 <= result.confidence <= 1 or not isinstance(result.flags, frozenset):
        raise ModelUnavailable()
    return result
