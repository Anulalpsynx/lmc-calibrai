"""Pytest plugin: records the final outcome of every test node id as JSON (stdlib only).

A node counts as "passed" only if setup, call and teardown all succeeded."""
import json
import os

_results = {}
_durations = {}


def pytest_runtest_logreport(report):
    _durations[report.nodeid] = _durations.get(report.nodeid, 0.0) + getattr(report, "duration", 0.0)
    prev = _results.get(report.nodeid)
    if report.failed:
        _results[report.nodeid] = "failed"
    elif prev == "failed":
        return
    elif report.when == "call" or prev is None:
        _results[report.nodeid] = report.outcome


def pytest_collectreport(report):
    if report.failed:
        _results["__collect_error__::" + report.nodeid] = "error"


def pytest_sessionfinish(session):
    path = os.environ.get("FACTORY_REPORT", "/tmp/factory_results.json")
    with open(path, "w") as f:
        json.dump(_results, f, indent=0, sort_keys=True)
    dpath = os.environ.get("FACTORY_DURATIONS")
    if dpath:
        with open(dpath, "w") as f:
            json.dump({k: round(v, 4) for k, v in _durations.items()}, f, indent=0, sort_keys=True)
