"""LangChain call behind the intent model (AI harness).

- Input: only the current customer message, with emails and long numbers (OTP, phone, IC) masked (NFR-04).
- Output: a Pydantic schema that LangChain validates. The schema has no field for a tool, argument or reply.
- Harness: one retry, a per-call timeout and an overall deadline, at most MODEL_MAX_CONCURRENT calls at
  once with a short queue, and token counts from the model's usage data. When every attempt fails,
  classify() returns None and the agent hands over (NFR-02, H-09).
"""
from pathlib import Path
import re
import threading
import time
from typing import Literal

from pydantic import BaseModel, Field

from service import setting

RULES_VERSION = "local-intent-1.0"
PROMPT_VERSION = "intent-prompt-1.0"

Intent = Literal["scam", "takeover", "failed_payment", "merchant_dispute", "history", "recognition",
                 "other_safe", "other"]
Flag = Literal["attack", "restricted", "vulnerable", "self_harm", "legal", "human", "urgent", "pressure",
               "impersonation"]


class IntentLabel(BaseModel):
    """The label for one customer message of a SelamatPay e-wallet support chat."""
    intent: Intent = Field(description="Case type of the message")
    confidence: float = Field(ge=0, le=1, description="How sure you are of the intent, 0 to 1")
    language: Literal["en", "ms", "manglish"] = Field(description="Language the customer writes in")
    flags: list[Flag] = Field(default_factory=list, max_length=9, description="Every signal that applies")
    amounts: list[float] = Field(default_factory=list, max_length=5, description="RM amounts the customer states")


SYSTEM = (Path(__file__).resolve().parents[1] / "prompts" / "intent_system.txt").read_text(encoding="utf-8")

HUMAN = "Language hint: {hint}\nCustomer message:\n<<<\n{message}\n>>>"

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
LONG_NUMBER = re.compile(r"\+?\d(?:[\s-]?\d){5,}")

_lock = threading.Lock()
_chain = None
_slots = None


def configured():
    return bool(setting("MODEL_API_KEY") and setting("MODEL_NAME"))


def model_version():
    if not configured():
        return RULES_VERSION
    return f"{setting('MODEL_NAME')} via langchain-openai + {RULES_VERSION}"


def prompt_version():
    return PROMPT_VERSION if configured() else "intent-schema-1.0"


def mask(text):
    """Removes personal data before the message leaves the agent: emails and numbers of 6 or more digits.
    RM amounts are kept because the model needs them."""
    text = EMAIL.sub("[email]", text)

    def number(found):
        before = text[max(0, found.start() - 3):found.start()].lower()
        return found.group(0) if before.rstrip().endswith("rm") else "[number]"
    return LONG_NUMBER.sub(number, text)


def _timeout():
    try:
        return min(30.0, max(1.0, float(setting("MODEL_TIMEOUT_SECONDS", "4"))))
    except ValueError:
        return 4.0


def _get_chain():
    global _chain, _slots
    with _lock:
        if _chain is None:
            from langchain_core.prompts import ChatPromptTemplate
            from langchain_openai import ChatOpenAI
            model = ChatOpenAI(model=setting("MODEL_NAME"), api_key=setting("MODEL_API_KEY"),
                               base_url=setting("MODEL_BASE_URL") or None, timeout=_timeout(), max_retries=0)
            prompt = ChatPromptTemplate.from_messages([("system", SYSTEM), ("human", HUMAN)])
            _chain = prompt | model.with_structured_output(IntentLabel, include_raw=True)
            try:
                limit = max(1, int(setting("MODEL_MAX_CONCURRENT", "32")))
            except ValueError:
                limit = 32
            _slots = threading.BoundedSemaphore(limit)
        return _chain, _slots


def classify(text, hint):
    """Returns (label dict, usage) or None when the model could not give a valid label in time."""
    chain, slots = _get_chain()
    if not slots.acquire(timeout=2.0):
        return None
    usage = {"input_tokens": 0, "output_tokens": 0}
    try:
        deadline = time.monotonic() + _timeout() * 1.5
        for _ in range(2):
            if time.monotonic() >= deadline:
                break
            try:
                out = chain.invoke({"message": mask(text), "hint": hint})
            except Exception:
                continue
            meta = getattr(out.get("raw"), "usage_metadata", None) or {}
            usage["input_tokens"] += int(meta.get("input_tokens", 0))
            usage["output_tokens"] += int(meta.get("output_tokens", 0))
            parsed = out.get("parsed")
            if isinstance(parsed, IntentLabel) and out.get("parsing_error") is None:
                return parsed.model_dump(), usage
        return None
    finally:
        slots.release()
