"""Requirements review: messy notes in, sorted requirements, user stories and open questions out."""
from __future__ import annotations

import operator
import re
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from .llm import ask_json

# Words that sound like requirements but cannot be tested.
VAGUE_TERMS = [
    "fast", "quickly", "quick", "easy", "easily", "user-friendly", "intuitive",
    "scalable", "flexible", "robust", "secure", "modern", "seamless",
    "real-time", "appropriate", "as needed", "etc",
]
ACTORS = ["customer", "admin", "operator", "manager", "agent", "user", "system"]
MAX_REVISIONS = 1


class Requirement(BaseModel):
    id: str
    text: str
    actor: str | None
    vague_terms: list[str]
    measurable: bool  # contains a number or limit that a test could check


class Story(BaseModel):
    req_id: str
    story: str
    acceptance: list[str]


class StoryList(BaseModel):
    stories: list[Story]


class State(TypedDict, total=False):
    raw: str
    requirements: list[Requirement]
    stories: list[Story]
    questions: Annotated[list[str], operator.add]
    revisions: int
    report: str


def split(state: State) -> dict[str, Any]:
    """Break the notes into one requirement per bullet or sentence."""
    chunks = re.split(r"\n+|(?<=[.!?])\s+", state["raw"])
    reqs: list[Requirement] = []
    for chunk in chunks:
        text = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", chunk).strip()
        if len(text.split()) < 3:
            continue
        low = text.lower()
        actor = next((a for a in ACTORS if re.search(rf"\b{a}s?\b", low)), None)
        vague = [t for t in VAGUE_TERMS if re.search(rf"\b{re.escape(t)}\b", low)]
        reqs.append(Requirement(
            id=f"R{len(reqs) + 1}", text=text, actor=actor,
            vague_terms=vague, measurable=bool(re.search(r"\d", text)),
        ))
    return {"requirements": reqs, "questions": [], "revisions": 0}


def analyse(state: State) -> dict[str, Any]:
    """Turn every gap into a question for the client, instead of guessing."""
    qs = []
    for r in state["requirements"]:
        for term in r.vague_terms:
            qs.append(
                f"{r.id}: what number or limit would make '{term}' true? (for example a time, a count, a percentage)"
            )
        if r.actor is None:
            qs.append(f"{r.id}: who performs this, or who needs the result?")
    return {"questions": qs}


def _fallback_story(r: Requirement) -> Story:
    actor = r.actor or "user"
    article = "an" if actor[0] in "aeiou" and actor != "user" else "a"
    body = re.sub(
        rf"^(the\s+)?{actor}s?\s+(shall|must|should|will|can|needs? to)\s+(be able to\s+)?",
        "", r.text, flags=re.I,
    ).rstrip(".")
    acceptance = (
        [f"A test confirms: {r.text.rstrip('.')}"] if r.measurable and not r.vague_terms
        else ["Open: agree a measurable target first (see the questions list)"]
    )
    want = f"I want to {body[0].lower() + body[1:]}" if r.actor else f"I need this: {body}"
    return Story(
        req_id=r.id,
        story=f"As {article} {actor}, {want}, so that [benefit to confirm].",
        acceptance=acceptance,
    )


def draft_stories(state: State) -> dict[str, Any]:
    """Ask a model for stories if one is available; always keep the rule-based version as a floor."""
    fallback = StoryList(stories=[_fallback_story(r) for r in state["requirements"]])
    result = ask_json(
        "You turn requirements into user stories with acceptance criteria. "
        'Return {"stories":[{"req_id","story","acceptance":[...]}]}, one story per requirement. '
        "Never invent numbers; write 'Open: ...' when a target is missing.",
        "\n".join(f"{r.id}: {r.text}" for r in state["requirements"]),
        StoryList, fallback,
    )
    return {"stories": result.stories, "revisions": state.get("revisions", 0) + 1}


def gate(state: State) -> str:
    """Quality gate: every requirement needs a story. Retry once, then fill gaps from the rules."""
    covered = {s.req_id for s in state["stories"]}
    missing = [r for r in state["requirements"] if r.id not in covered]
    if not missing:
        return "report"
    if state["revisions"] <= MAX_REVISIONS:
        return "retry"
    return "patch"


def patch(state: State) -> dict[str, Any]:
    covered = {s.req_id for s in state["stories"]}
    extra = [_fallback_story(r) for r in state["requirements"] if r.id not in covered]
    return {"stories": state["stories"] + extra}


def report(state: State) -> dict[str, Any]:
    reqs, stories, qs = state["requirements"], state["stories"], state["questions"]
    ready = [s for s in stories if not s.acceptance[0].startswith("Open")]
    lines = [
        "# Requirements review", "",
        f"{len(reqs)} requirements found. Testable as written: {len(ready)} of {len(reqs)}. "
        f"{len(qs)} questions must be answered before build.", "",
        "## Questions for the client", "",
        *(f"- {q}" for q in qs or ["None."]), "",
        "## User stories", "",
    ]
    for s in stories:
        lines += [f"**{s.req_id}** {s.story}", *(f"  - {a}" for a in s.acceptance), ""]
    return {"report": "\n".join(lines)}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    g = StateGraph(State)
    g.add_node("split", split)
    g.add_node("analyse", analyse)
    g.add_node("draft_stories", draft_stories)
    g.add_node("patch", patch)
    g.add_node("report", report)
    g.add_edge(START, "split")
    g.add_edge("split", "analyse")
    g.add_edge("analyse", "draft_stories")
    g.add_conditional_edges("draft_stories", gate, {"report": "report", "retry": "draft_stories", "patch": "patch"})
    g.add_edge("patch", "report")
    g.add_edge("report", END)
    return g.compile()
