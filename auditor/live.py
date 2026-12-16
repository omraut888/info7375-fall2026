"""The live-call tool (the only code allowed to reach the API). INTERFACE ONLY."""


def live_judge(posting, *, mode):
    """Send one posting to the real judge. Raise errors.LiveCallRefused, before
    any client is constructed, unless mode == "live"."""
    raise NotImplementedError
