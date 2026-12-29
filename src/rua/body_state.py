from dataclasses import dataclass


@dataclass(frozen=True)
class BodyState:
    fresh: bool
    localized: bool
    blocked: bool

    @property
    def ready(self):
        return self.fresh and self.localized and not self.blocked


def estimate(signals):
    """Missing or malformed telemetry never grants movement."""
    return BodyState(signals.get("fresh") is True,
                     signals.get("localized") is True,
                     signals.get("blocked") is not False)
