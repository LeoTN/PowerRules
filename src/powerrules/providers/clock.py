from datetime import datetime
from typing import Protocol


class ClockProvider(Protocol):
    def now(self) -> datetime:
        """Return the current date and time."""
        ...

    def monotonic(self) -> float:
        """Return a monotonic time in seconds.

        The reference point is undefined, so only differences between two values are meaningful.
        The value is not affected by changes of the system time.
        """
        ...
