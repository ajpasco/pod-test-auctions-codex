"""Decision rules for separate launch rehearsals. All inputs here are synthetic."""

from copy import deepcopy

import pytest
from load.proof import holds


@pytest.fixture
def evidence():
    return dict(
        proofs={
            name: "pass"
            for name in (
                "rush restart seller repeated delayed tamper permissions privacy tie identity "
                "cancel deletion load search restore rollback scans mockup github admin"
            ).split()
        },
        event={"invited": 2, "completed": True},
        closed=["a", "b"],
        verified=["b", "a"],
        high=0,
        alerts={"web": 300, "api": 2, "worker": 10},
        page_p95=2000,
        search_p95=1000,
        listings=100000,
        load=dict(
            viewers=1000,
            seconds=60,
            replicas=2,
            responses={"200": 3000},
            accepted=3000,
            reconciled=True,
            bid_p95=500,
            public_max=1000,
            private_max=999,
        ),
        rush=dict(
            accounts=50,
            responses={"200": 150, "422": 50},
            accepted=150,
            reconciled=True,
        ),
        recovery=dict(
            private=True,
            previous_night=True,
            isolated=True,
            outbound=False,
            keys=True,
            photos=True,
            deletions=True,
            compatible=True,
            ready=True,
            heartbeat=True,
            catch_up=True,
            uninterrupted=True,
            broken_release=True,
            rollback_seconds=600,
            bids_equal=True,
            results_equal=True,
        ),
        cards=[
            dict(
                maximum=n,
                second=n,
                hosted=True,
                charges=[n],
                fee=5000000,
                seller=n - 5000000,
            )
            for n in (99999999, 100000000)
        ],
        clock=[
            dict(
                renewed=r,
                fractional=f,
                confirmed=t,
                signed=int(t),
                arrival=5,
                corrections=int(t < 0),
                paid=t < 0,
            )
            for r in (False, True)
            for f in (False, True)
            for t in (-1, 0, 0.25, 1)
        ],
    )


def test_invited_event_and_all_logs(evidence):
    assert holds(evidence) == []
    assert holds({})
    for key in evidence["proofs"]:
        assert holds(evidence | {"proofs": evidence["proofs"] | {key: "pending"}})
    assert holds(evidence | {"verified": ["a", "a"]})
    assert holds(evidence | {"event": {"invited": 0, "completed": True}})


def test_performance_and_bid_reconciliation(evidence):
    for key in ("page_p95", "search_p95"):
        assert holds(evidence | {key: evidence[key] + 1})
    assert holds(evidence | {"listings": 99999})
    for key in (
        "bid_p95",
        "private_max",
        "public_max",
        "viewers",
        "seconds",
        "replicas",
    ):
        value = evidence["load"][key]
        assert holds(
            evidence
            | {
                "load": evidence["load"]
                | {key: value + 10 if "p95" in key or "max" in key else value - 1}
            }
        )
    for run in ("load", "rush"):
        for change in (
            dict(reconciled=False),
            dict(accepted=1),
            dict(responses={"503": 1}),
        ):
            reasons = holds(evidence | {run: evidence[run] | change})
            assert reasons
            if "responses" in change:
                assert "503" in str(reasons)


def test_scan_and_inbox(evidence):
    assert holds(evidence | {"high": 1})
    for service in evidence["alerts"]:
        assert holds(evidence | {"alerts": evidence["alerts"] | {service: 301}})
        assert holds(evidence | {"alerts": {service: 0}})


def test_restore_rollback_and_rolling_handoff(evidence):
    for key, value in evidence["recovery"].items():
        change = 601 if key == "rollback_seconds" else not value
        assert holds(evidence | {"recovery": evidence["recovery"] | {key: change}})


def test_two_equal_maxima_and_one_hosted_charge(evidence):
    for i in range(2):
        for change in (
            dict(hosted=False),
            dict(second=1),
            dict(charges=[1, 2]),
            dict(fee=4999999),
            dict(seller=1),
        ):
            other = deepcopy(evidence)
            other["cards"][i].update(change)
            assert "founder" in str(holds(other))


def test_provider_clock_is_separate_from_arrival(evidence):
    assert holds(evidence | {"clock": evidence["clock"][:-1]})
    for i, change in [
        (0, dict(signed=0)),
        (0, dict(corrections=2)),
        (1, dict(paid=True)),
        (2, dict(confirmed=None)),
        (7, dict(arrival=-1)),
    ]:
        other = deepcopy(evidence)
        other["clock"][i].update(change)
        assert "founder" in str(holds(other))
