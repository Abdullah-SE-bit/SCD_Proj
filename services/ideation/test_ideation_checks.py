"""Ideas are not renamed copies and do not ignore the student's hours (CMN-007)."""

from ideation_fakes import STUDENT, World, found, idea
from scd_ideation import debate, roles


def run(world, wanted=1):
    return debate.run(world.others, world.tracer, STUDENT, None, wanted, "run-1")


def test_an_idea_needing_more_hours_than_the_student_has_is_dropped_before_the_debate():
    world = World([[idea("Huge platform", hours=900)], [idea("Small helper", hours=200)]])
    result = run(world)
    assert [i["title"] for i in result["ideas"]] == ["Small helper"] and result["rounds"] == 2
    assert result["dropped"] == [{"title": "Huge platform", "round": 1, "why": "needs 900 hours; the student has 200"}]
    assert len(world.roles_asked(roles.SKEPTIC)) == 1  # the dropped idea was not argued about
    assert world.records()[0]["output"]["proposed"] == ["Huge platform"]


def test_an_idea_with_an_existing_products_name_is_dropped():
    world = World([[idea("Study-Planner")], [idea("Note quizzer")]])
    world.search_results = [found(0, "someone/study_planner. A planner for students.")]
    result = run(world)
    assert [i["title"] for i in result["ideas"]] == ["Note quizzer"]
    assert result["dropped"][0]["why"] == "a product of this name exists: https://x/kb0"


def test_an_idea_the_critic_finds_already_offered_is_dropped():
    copied = "Plans revision timetables for students."
    world = World([[idea("Timewise", text=copied)], [idea("Note quizzer")]], supported=[debate.SAME + copied])
    result = run(world)
    assert [i["title"] for i in result["ideas"]] == ["Note quizzer"]
    assert result["dropped"][0]["why"] == "already offered by https://x/kb0"


def test_only_the_nearest_results_are_compared():
    world = World([[idea("Note quizzer")]])
    world.search_results = [found(n) for n in range(9)]
    run(world)
    compared = [c for url, body in world.asked if url.endswith("/check") for c in body["claims"]]
    assert len(compared) == debate.DUPLICATE_CARDS


def test_many_claims_go_to_the_critic_in_batches_it_accepts():
    world = World([])
    known = {f"kb{n}#c0": found(n) for n in range(5)}
    raised = [{"text": f"claim {n}", "evidence_ids": [f"kb{n % 5}#c0"]} for n in range(45)]
    world.supported = {"claim 44"}
    assert debate.checked(world.others, raised, known, "run-1") == {44}
    assert [len(body["claims"]) for url, body in world.asked] == [20, 20, 5]
