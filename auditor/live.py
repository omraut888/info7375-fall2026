"""The live-call tool: the only module allowed to import a network or
messaging library (DECISIONS D9). INTERFACE ONLY."""


def live_judge(posting, *, mode):
    """Send one posting to the real judge. Raise errors.LiveCallRefused, before
    any client is constructed, unless mode == "live"."""
    raise NotImplementedError
