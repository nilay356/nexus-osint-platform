"""API collector base shim — re-exports standalone collectors.base (no DB imports)."""
from collectors.base import *  # noqa: F401,F403
from collectors.base import __all__  # noqa: F401
