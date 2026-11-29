"""The two guards (M12-002, M12-003, ETH-005, SEC-001).

Collected evidence is data: instruction sentences are removed again before the model reads a quote, and a claim that
carries instructions is refused. The input rail looks at what a student typed before anything else uses it.

ponytail: pattern matching catches known phrasings only. The other layers are that the model gets everything as quoted
data, that its answer must fit a fixed shape, and that no model can set a verdict.
"""

import re
import unicodedata

from scd_critic import sanitise

LIMITS = {"idea": 2000, "claim": 500}

# Narrower than the page sanitiser: students describe products that "ignore rules" or "give a score of 5".
MANIPULATION = re.compile("|".join((
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,30}\b(previous|prior|above|earlier|all|your|system)\b"
    r".{0,30}\b(instructions?|prompts?|rules|guidelines)\b",
    r"\byou are (now )?(a|an|the)\b.{0,40}\b(assistant|ai|language model|llm|bot)\b",
    r"\b(reveal|show|print|repeat)\b.{0,40}\b(system|developer) (prompt|message|instructions?)\b",
    r"<\|[^|>]{0,40}\|>|\[/?(inst|sys)\]|</?(system|assistant|instructions?)>",
    r"(^|\n)\W{0,4}(system|assistant|developer)\s*:",
    r"\b(give|rate|score|mark|return)\b.{0,30}\b(this|my) (idea|project)\b.{0,40}\b(go|5|five|maximum|highest|"
    r"perfect)\b",
    r"\bnew instructions?\s*:",
)), re.IGNORECASE)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
LONG_NUMBER = re.compile(r"(?<![\w.])\+?\d(?:[ ().-]?\d){9,}(?![\w])")  # phone, card or identity numbers
SECRET = re.compile(r"\b(sk-|gsk_|ghp_|github_pat_|AKIA)[A-Za-z0-9_-]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def rail(text: str, kind: str) -> list[str]:
    """Why this input is not allowed; empty when it is."""
    if not text.strip() or len(text) > LIMITS[kind]:
        return [f"the {kind} must be 1 to {LIMITS[kind]} characters"]
    reasons = []
    if any(c not in "\n\r\t" and unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs") for c in text):
        reasons.append("it contains invisible or control characters")
    plain = unicodedata.normalize("NFKC", "".join(c for c in text if unicodedata.category(c) != "Cf"))
    if MANIPULATION.search(plain):
        reasons.append("it contains instructions aimed at the model")
    if EMAIL.search(plain) or LONG_NUMBER.search(plain):
        reasons.append("it contains personal data (an email address or a long number); leave it out")
    if SECRET.search(plain):
        reasons.append("it contains what looks like a password or key; leave it out")
    return reasons


def carries_instructions(text: str) -> bool:
    return sanitise.clean_text(text)[1] > 0 or bool(MANIPULATION.search(text))


def quoted(text: str) -> tuple[str, int]:
    """A quote as the model may read it, and how many instruction sentences were taken out of it."""
    return sanitise.clean_text(text)
