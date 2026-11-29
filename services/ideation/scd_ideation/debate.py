"""The debate (Description Figure 2, steps 1 to 6): at most three rounds of Ideator, Gap Analyst, Skeptic and critic.

An idea the Skeptic defeats with an objection the critic (M12) supports is dropped; objections the critic does not
support count for nothing (DSC-002, DSC-003). A later round only replaces what was dropped.

Two checks drop ideas whatever the roles say (CMN-007): more hours than the student has, and a product the knowledge
base already holds, found by its name or by the critic agreeing that it offers the same thing.
"""

import re
from typing import Any

from scd_ideation import material, roles
from scd_ideation.calls import Others
from scd_ideation.trace import Tracer

MAX_ROUNDS = 3  # DSC-003; the same limit as `debate.max_rounds` in the verdict rules
CLAIMS_PER_CHECK, EVIDENCE_PER_IDEA = 20, 5  # M12 takes at most 20 claims
EVIDENCE = ("evidence_id", "card_id", "quote", "source", "url", "retrieved_at")
DUPLICATE_CARDS = 3  # the search results nearest to an idea that are compared with it
SAME = "The product in this evidence already offers the same users the same core features as this idea: "


def shown(items: list[dict[str, str]]) -> list[dict[str, str]]:
    """What a role reads of an evidence item."""
    return [{key: item[key] for key in ("evidence_id", "quote", "source")} for item in items]


def checked(others: Others, raised: list[dict[str, Any]], known: dict[str, dict[str, str]],
            run_id: str) -> set[int]:
    """The positions in `raised` of the objections the critic supports."""
    supported: set[int] = set()
    for start in range(0, len(raised), CLAIMS_PER_CHECK):
        batch = raised[start:start + CLAIMS_PER_CHECK]
        claims = [{"claim_id": str(start + n), "text": item["text"][:500], "evidence_ids": item["evidence_ids"]}
                  for n, item in enumerate(batch)]
        used = {i for item in batch for i in item["evidence_ids"]}
        found = others.supported(claims, [known[i] for i in sorted(used)][:50], run_id)
        supported |= {int(claim_id) for claim_id in found}
    return supported


def plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.casefold())


def named(quote: str) -> str:
    """The product name a card's text starts with ("owner/name. ..." for repositories)."""
    return plain(quote.split(".")[0].split("/")[-1])


def duplicates(others: Others, ideas: list[dict[str, Any]], known: dict[str, dict[str, str]],
               run_id: str) -> dict[str, str]:
    """idea id -> why it is a copy of an existing product."""
    why: dict[str, str] = {}
    claims: list[dict[str, Any]] = []
    for idea in ideas:
        for evidence_id in idea["found"][:DUPLICATE_CARDS]:
            if plain(idea["title"]) == named(known[evidence_id]["quote"]):
                why.setdefault(idea["idea_id"], f"a product of this name exists: {known[evidence_id]['url']}")
            claims.append({"idea_id": idea["idea_id"], "text": SAME + idea["text"], "evidence_ids": [evidence_id]})
    claims = [c for c in claims if c["idea_id"] not in why]
    for position in sorted(checked(others, claims, known, run_id) if claims else ()):
        claim = claims[position]
        why.setdefault(claim["idea_id"], f"already offered by {known[claim['evidence_ids'][0]]['url']}")
    return why


def propose(others: Others, student: dict[str, Any], niches: list[dict[str, Any]],
            gaps: dict[str, dict[str, str]], wanted: int, past: dict[str, Any], run_id: str) -> list[dict[str, Any]]:
    asked = {"student": student, "wanted": wanted, "niches": [n["name"] for n in niches],
             "gaps": [{**item, "niche": gaps[item["evidence_id"]]["niche"]} for item in shown(list(gaps.values()))],
             **past}
    return others.ask(roles.IDEATOR, asked, lambda answer: roles.proposals(
        answer, {n["name"] for n in niches}, set(gaps), wanted), run_id)


def examine(others: Others, ideas: list[dict[str, Any]], gaps: dict[str, dict[str, str]],
            run_id: str) -> tuple[dict[str, dict[str, str]], list[dict[str, Any]]]:
    """Gap Analyst then Skeptic over one round's ideas. Returns the evidence seen and the objections raised."""
    known: dict[str, dict[str, str]] = {}
    for idea in ideas:
        found = others.search(idea["text"], run_id)[:EVIDENCE_PER_IDEA]
        for item in [*found, *(gaps[i] for i in idea["gap_ids"])]:
            known.setdefault(item["evidence_id"], {key: item[key] for key in EVIDENCE})
        idea["evidence_ids"] = list(dict.fromkeys([*idea["gap_ids"], *(item["evidence_id"] for item in found)]))
        idea["found"] = [item["evidence_id"] for item in found]
    asked = {"ideas": [{k: idea[k] for k in ("idea_id", "title", "text", "effort_hours", "evidence_ids")}
                       for idea in ideas], "evidence": shown(list(known.values()))}
    ids = {idea["idea_id"] for idea in ideas}
    analysed = others.ask(roles.ANALYST, asked, lambda a: roles.analysis(a, ids, set(known)), run_id)
    for idea in ideas:
        idea.update(analysed.get(idea["idea_id"], {"complaints": [], "missing_features": []}))
    raised = others.ask(roles.SKEPTIC, asked, lambda a: roles.objections(a, ids, set(known)), run_id)
    return known, raised


def run(others: Others, tracer: Tracer, student: dict[str, Any], niche: str | None, wanted: int,
        run_id: str) -> dict[str, Any]:
    """Up to `wanted` surviving ideas, each with the gaps it answers and the supported objections against it."""
    held = others.niches(run_id)
    niches = material.choose(held["niches"], student["interests"], niche)
    gaps = material.gap_evidence(niches, held.get("as_of") or "unknown")
    survivors: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    evidence: dict[str, dict[str, str]] = {}
    rounds = 0
    while len(survivors) < wanted and rounds < MAX_ROUNDS:
        rounds += 1
        past = {"avoid": [i["title"] for i in survivors] + [d["title"] for d in dropped],
                "defeated": [{"title": d["title"], "why": d["why"]} for d in dropped]}
        ideas = propose(others, student, niches, gaps, wanted - len(survivors), past, run_id)
        proposed = [idea["title"] for idea in ideas]
        for number, idea in enumerate(ideas, 1):
            idea["idea_id"], idea["round"] = f"r{rounds}i{number}", rounds
        for idea in [i for i in ideas if i["effort_hours"] > student["available_hours"]]:
            ideas.remove(idea)
            dropped.append({"title": idea["title"], "round": rounds, "why": f"needs {idea['effort_hours']:g} hours; "
                            f"the student has {student['available_hours']:g}"})
        known, raised = examine(others, ideas, gaps, run_id) if ideas else ({}, [])
        copies = duplicates(others, ideas, known, run_id) if ideas else {}
        supported = checked(others, raised, known, run_id) if raised else set()
        for idea in ideas:
            mine = [(n, o) for n, o in enumerate(raised) if o["idea_id"] == idea["idea_id"]]
            idea["objections"] = [{k: o[k] for k in ("text", "evidence_ids", "fatal")}
                                  for n, o in mine if n in supported]
            idea["unsupported_objections"] = len(mine) - len(idea["objections"])
            fatal = ([copies[idea["idea_id"]]] if idea["idea_id"] in copies else
                     [o["text"] for o in idea["objections"] if o["fatal"]])
            if fatal:
                dropped.append({"title": idea["title"], "round": rounds, "why": fatal[0]})
            else:
                survivors.append(idea)
        evidence.update(known)
        tracer.record(run_id, "tool_call", "debate_round",
                      {"round": rounds, "niches": [n["name"] for n in niches], "avoid": past["avoid"]},
                      {"proposed": proposed, "objections": len(raised),
                       "supported": len(supported), "dropped": [d for d in dropped if d["round"] == rounds]})
    used = {i for idea in survivors for i in idea["evidence_ids"]}
    for idea in survivors:
        idea.pop("found", None)
    return {"ideas": survivors, "dropped": dropped, "rounds": rounds,
            "niches": [{k: n.get(k) for k in ("name", "title", "label")} for n in niches],
            "evidence": [evidence[i] for i in sorted(used) if i in evidence]}
