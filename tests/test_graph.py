from req_review.graph import Story, build_graph, gate

NOTES = """
- The system should be fast and easy to use.
- Search results should appear within 2 seconds for up to 10,000 orders.
- Notifications are sent when an order ships.
"""


def run(text=NOTES):
    return build_graph().invoke({"raw": text})


def test_vague_requirement_becomes_a_question_not_a_guess():
    out = run()
    qs = " ".join(out["questions"])
    assert "'fast'" in qs and "'easy'" in qs
    assert not any("2 seconds" in q for q in out["questions"])


def test_measurable_requirement_is_testable_as_written():
    out = run()
    story = next(s for s in out["stories"] if s.req_id == "R2")
    assert story.acceptance[0].startswith("A test confirms")


def test_missing_actor_is_asked_about():
    assert any(q.startswith("R3") and "who" in q for q in run()["questions"])


def test_every_requirement_gets_a_story_and_report_is_written():
    out = run()
    assert {s.req_id for s in out["stories"]} == {r.id for r in out["requirements"]}
    assert out["report"].startswith("# Requirements review")


def test_gate_retries_once_then_patches():
    reqs = run()["requirements"]
    state = {"requirements": reqs, "stories": [Story(req_id="R1", story="x", acceptance=["Open"])]}
    assert gate({**state, "revisions": 1}) == "retry"
    assert gate({**state, "revisions": 2}) == "patch"


def test_model_that_forgets_requirements_is_retried_then_patched():
    import json

    from req_review import llm

    calls = []

    def forgetful(system, user):
        calls.append(1)
        story = {"req_id": "R1", "story": "As a user, I want x", "acceptance": ["Open: later"]}
        return json.dumps({"stories": [story]})

    llm.set_client(forgetful)
    try:
        out = run()
    finally:
        llm.set_client(None)
    assert len(calls) == 2  # one try, one retry
    assert {s.req_id for s in out["stories"]} == {"R1", "R2", "R3"}  # gaps filled by rules
