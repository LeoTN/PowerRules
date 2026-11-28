import pytest

from powerrules.conditions.hysteresis import HysteresisCondition
from powerrules.engine.exceptions import (
    ConditionEvaluationError,
    FileIntegrityError,
)
from tests.factories import make_clock_provider, make_condition
from tests.helpers import DEFAULT_NOW_SATURDAY_NOON

MATCH_AFTER = 10
UNMATCH_AFTER = 5

# Time in seconds, result of the nested condition, expected result of the hysteresis condition
Step = tuple[float, bool, bool]

ZERO_DELAY_STEPS = [(0, True, True), (1, False, False), (2, True, True)]


def test_hysteresis_condition_requires_at_least_one_delay() -> None:
    with pytest.raises(ValueError):
        HysteresisCondition(
            clock_provider=make_clock_provider(DEFAULT_NOW_SATURDAY_NOON),
            nested_condition=make_condition(),
            match_after=None,
            unmatch_after=None,
        )


@pytest.mark.parametrize(
    ("match_after", "unmatch_after", "steps"),
    [
        # Only match_after
        pytest.param(
            MATCH_AFTER,
            None,
            [
                (0, True, False),
                (5, True, False),
                (9, True, False),
                (10, True, True),
                (11, True, True),
            ],
            id="match-after-matches-exactly-at-limit",
        ),
        pytest.param(
            MATCH_AFTER,
            None,
            [
                (0, True, False),
                (8, False, False),
                (9, True, False),
                (18, True, False),
                (19, True, True),
            ],
            id="match-after-interruption-restarts-the-wait",
        ),
        pytest.param(
            MATCH_AFTER,
            None,
            [(0, True, False), (10, True, True), (11, False, False), (12, True, False)],
            id="match-after-stops-immediately-and-waits-again",
        ),
        pytest.param(
            MATCH_AFTER,
            None,
            [(0, False, False), (10, False, False), (100, False, False)],
            id="match-after-never-matches-without-nested-match",
        ),
        # Only unmatch_after
        pytest.param(
            None,
            UNMATCH_AFTER,
            [(0, True, True)],
            id="unmatch-after-matches-immediately",
        ),
        pytest.param(
            None,
            UNMATCH_AFTER,
            [(0, True, True), (1, False, True), (5, False, True), (6, False, False)],
            id="unmatch-after-stops-exactly-at-limit",
        ),
        pytest.param(
            None,
            UNMATCH_AFTER,
            [
                (0, True, True),
                (1, False, True),
                (4, True, True),
                (5, False, True),
                (9, False, True),
                (10, False, False),
            ],
            id="unmatch-after-match-during-hold-restarts-the-hold",
        ),
        pytest.param(
            None,
            UNMATCH_AFTER,
            [(0, False, False), (100, False, False)],
            id="unmatch-after-never-matches-without-nested-match",
        ),
        # Both
        pytest.param(
            MATCH_AFTER,
            UNMATCH_AFTER,
            [
                (0, True, False),
                (10, True, True),
                (11, False, True),
                (16, False, False),
                (17, True, False),
                (26, True, False),
                (27, True, True),
            ],
            id="both-full-cycle-waits-for-match-after-again",
        ),
        pytest.param(
            MATCH_AFTER,
            UNMATCH_AFTER,
            [
                (0, True, False),
                (10, True, True),
                (11, False, True),
                (12, True, True),
                (13, False, True),
                (17, False, True),
                (18, False, False),
            ],
            id="both-return-during-hold-stays-active",
        ),
        pytest.param(
            MATCH_AFTER,
            UNMATCH_AFTER,
            [
                (0, True, False),
                (9, True, False),
                (10, False, False),
                (11, True, False),
                (20, True, False),
                (21, True, True),
            ],
            id="both-gap-before-activation-restarts-match-after",
        ),
        # Zero delays
        pytest.param(0, None, ZERO_DELAY_STEPS, id="zero-match-after"),
        pytest.param(None, 0, ZERO_DELAY_STEPS, id="zero-unmatch-after"),
        pytest.param(0, 0, ZERO_DELAY_STEPS, id="zero-both"),
    ],
)
def test_hysteresis_condition_evaluate_over_time(
    match_after: float | None,
    unmatch_after: float | None,
    steps: list[Step],
) -> None:
    clock_provider = make_clock_provider(DEFAULT_NOW_SATURDAY_NOON)
    clock_provider.monotonic.side_effect = [time for time, _, _ in steps]
    nested_condition = make_condition()
    nested_condition.evaluate.side_effect = [nested for _, nested, _ in steps]
    condition = HysteresisCondition(
        clock_provider=clock_provider,
        nested_condition=nested_condition,
        match_after=match_after,
        unmatch_after=unmatch_after,
    )

    results = [condition.evaluate() for _ in steps]

    assert results == [expected for *_, expected in steps]


def test_hysteresis_condition_evaluates_nested_condition_on_every_evaluation() -> None:
    nested_condition = make_condition(result=False)
    condition = HysteresisCondition(
        clock_provider=make_clock_provider(DEFAULT_NOW_SATURDAY_NOON),
        nested_condition=nested_condition,
        match_after=MATCH_AFTER,
        unmatch_after=UNMATCH_AFTER,
    )

    for _ in range(3):
        condition.evaluate()

    assert nested_condition.evaluate.call_count == 3


@pytest.mark.parametrize(
    "error",
    [ConditionEvaluationError("failed"), FileIntegrityError("modified")],
)
def test_hysteresis_condition_propagates_errors_of_nested_condition(
    error: Exception,
) -> None:
    nested_condition = make_condition()
    nested_condition.evaluate.side_effect = error
    condition = HysteresisCondition(
        clock_provider=make_clock_provider(DEFAULT_NOW_SATURDAY_NOON),
        nested_condition=nested_condition,
        match_after=MATCH_AFTER,
    )

    with pytest.raises(type(error)):
        condition.evaluate()
