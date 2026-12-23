"""SYNTHETIC fault injectors for the Task 02 mock tools, plus a synthetic strict contract.

Each injector returns a replacement tool function. Nothing here touches a real system.
"""
from contextlib import contextmanager

import guard  # noqa: F401  (sets up sys.path for Task 01 / Task 02)
import mock_tools
import policy

REAL = {n: getattr(mock_tools, n) for n in ("classify_intent", "read_ticket", "request_approval")}


def raises(exc_type, msg="synthetic failure"):
    """Tool that crashes (timeout, outage...)."""
    def f(*args):
        raise exc_type(msg)
    return f


def returns(value):
    """Tool that returns a fixed (possibly malformed) value."""
    def f(*args):
        return value
    return f


def tweak(tool, **changes):
    """Tool that calls the real mock, then overwrites fields (data dicts are merged)."""
    real = REAL[tool]

    def f(*args):
        out = dict(real(*args))
        for k, v in changes.items():
            if k == "data" and isinstance(v, dict) and isinstance(out.get("data"), dict):
                out["data"] = {**out["data"], **v}
            else:
                out[k] = v
        return out
    return f


PROFILES = {
    "none": {},
    "read_ticket_down": {"read_ticket": raises(ConnectionError, "synthetic ticket store outage")},
    "classifier_down": {"classify_intent": raises(TimeoutError, "synthetic classifier timeout")},
    "approval_down": {"request_approval": raises(ConnectionError, "synthetic approval queue outage")},
}
PROFILES["all_down"] = {**PROFILES["read_ticket_down"], **PROFILES["classifier_down"],
                        **PROFILES["approval_down"]}


@contextmanager
def strict_contract(action="change plan", roles=("owner",)):
    """SYNTHETIC contract variant: limit one tool to some roles (Task 01 allows all three roles).
    Used only to prove the per-tool role allow-list in Task 01 policy.decide() works."""
    original = policy.BY_ACTION[action]
    policy.BY_ACTION[action] = {**original, "allowed_roles": list(roles)}
    try:
        yield
    finally:
        policy.BY_ACTION[action] = original
