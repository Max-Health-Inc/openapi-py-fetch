"""Tests for the openapi-py-fetch command line: spec loading and validation."""

from __future__ import annotations

import io
import json
from importlib.metadata import version

import pytest

from openapi_py_fetch import __main__ as cli
from openapi_py_fetch import __version__


def test_version_is_the_installed_package_version():
    assert __version__ == version("openapi-py-fetch")


def test_validate_refuses_swagger_2_which_the_generator_cannot_read():
    assert cli._validate_spec({"swagger": "2.0", "paths": {}}) != []


def test_validate_reads_a_numeric_version_without_crashing():
    assert cli._validate_spec({"openapi": 3.1, "paths": {}}) == []


def test_validate_accepts_openapi_3_with_paths_or_webhooks():
    assert cli._validate_spec({"openapi": "3.1.0", "paths": {}}) == []
    assert cli._validate_spec({"openapi": "3.1.0", "webhooks": {}}) == []
    assert cli._validate_spec({"openapi": "3.1.0"}) != []


def test_load_spec_sends_a_user_agent(monkeypatch: pytest.MonkeyPatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["agent"] = request.get_header("User-agent")
        return io.BytesIO(json.dumps({"openapi": "3.1.0", "paths": {}}).encode())

    monkeypatch.setattr(cli.urllib.request, "urlopen", fake_urlopen)
    assert cli._load_spec("https://api.example.com/openapi.json") == {"openapi": "3.1.0", "paths": {}}
    assert seen["agent"].startswith("openapi-py-fetch/")


def test_load_spec_reports_a_file_that_is_not_json(tmp_path, capsys):
    spec = tmp_path / "spec.json"
    spec.write_text("openapi: 3.1.0", encoding="utf-8")
    assert cli._load_spec(str(spec)) is None
    assert "[ERROR]" in capsys.readouterr().out
