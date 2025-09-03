class RoundRobinCounter:
    """Counter which can be increased and decreased. Starts from maximum if decreased below the minimum and
    vice versa.
    """

    def __init__(self, maximum: int, start: int = 0):
        self._maximum = maximum
        self._ctr = start

    def increase(self) -> None:
        if self._ctr >= self._maximum:
            self._ctr = 0
        else:
            self._ctr += 1

    def decrease(self) -> None:
        if self._ctr <= 0:
            self._ctr = self._maximum
        else:
            self._ctr -= 1

    @property
    def count(self) -> int:
        return self._ctr
