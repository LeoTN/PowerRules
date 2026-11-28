import time
from datetime import datetime


class SystemClockProvider:
    def now(self) -> datetime:
        """Return the current system date and time."""
        return datetime.now()  # noqa: DTZ005 (naive time is used intentionally)

    def monotonic(self) -> float:
        """Return a monotonic time in seconds.

        The reference point is undefined, so only differences between two values are meaningful.
        The value is not affected by changes of the system time.
        """
        return time.monotonic()
