"""A simple focus timer. Finishing a session earns coins and XP; stopping early earns nothing."""

import time

PRESETS = (10, 25, 50)


def reward_for(minutes):
    """(coins, xp): one coin per 5 minutes, at least 2."""
    return max(2, minutes // 5), max(1, minutes // 5)


class FocusTimer:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self.minutes = 0
        self._end = None

    @property
    def running(self):
        return self._end is not None

    def start(self, minutes):
        self.minutes = minutes
        self._end = self._clock() + minutes * 60

    def remaining(self):
        return 0.0 if self._end is None else max(0.0, self._end - self._clock())

    def label(self):
        sec = int(round(self.remaining()))
        return f"{sec // 60:02d}:{sec % 60:02d}"

    def done(self):
        return self.running and self.remaining() <= 0

    def stop(self):
        self._end = None

    def finish(self):
        """Returns (coins, xp) for a completed session, or None if there was nothing to finish."""
        if not self.done():
            return None
        minutes = self.minutes
        self.stop()
        return reward_for(minutes)
