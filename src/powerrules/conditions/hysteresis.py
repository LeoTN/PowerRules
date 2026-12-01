import logging

from powerrules.conditions.base import Condition
from powerrules.providers.clock import ClockProvider

logger = logging.getLogger(__name__)


class HysteresisCondition:
    def __init__(
        self,
        *,
        clock_provider: ClockProvider,
        nested_condition: Condition,
        match_after: float | None = None,
        unmatch_after: float | None = None,
    ):
        # This is usually verified by Pydantic
        if match_after is None and unmatch_after is None:
            raise ValueError(
                "A hysteresis condition requires at least one criterion of 'match_after' or 'unmatch_after'"
            )

        self.clock_provider = clock_provider
        self.nested_condition = nested_condition
        self.match_after = match_after
        self.unmatch_after = unmatch_after
        self._pending_since: float | None = None
        self._active: bool = False

    def evaluate(self) -> bool:
        """Evaluate the nested condition and apply the configured delays to its result.

        Returns:
            True if the hysteresis condition is active, otherwise False.

        Raises:
            ConditionEvaluationError: If the nested condition cannot be evaluated.
            FileIntegrityError: If trust is required and a trusted file of a nested command condition
                cannot be read, is not trusted yet or was modified.
        """
        now = self.clock_provider.monotonic()
        matched = self.nested_condition.evaluate()

        # The nested condition agrees with the current state, so there is nothing to wait for
        if matched == self._active:
            self._pending_since = None
            return self._active

        if self._pending_since is None:
            self._pending_since = now

        delay = self.match_after if matched else self.unmatch_after
        elapsed = now - self._pending_since

        if delay is not None and elapsed < delay:
            logger.debug(
                f"Hysteresis condition stays {'inactive' if matched else 'active'}, "
                f"the nested condition {'matched' if matched else 'did not match'} for {elapsed:g} of {delay:g} seconds"
            )
            return self._active

        self._active = matched
        self._pending_since = None
        logger.debug(
            f"Hysteresis condition is now {'active' if matched else 'inactive'}, "
            f"the nested condition {'matched' if matched else 'did not match'} for {elapsed:g} seconds"
        )

        return self._active
