"""Tests of check-secret.sh with a fake kubectl, and of the values blocks of internal.yml.

The values are fake. The comparison must pass on equal bytes, fail on one
different byte, a missing key or an extra key, and never print a value.
"""

import base64
import json
import re
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "check-secret.sh"
EXPECTED = json.loads((HERE / "expected-secret.json").read_text())
INTERNAL = HERE.parents[2] / ".github" / "workflows" / "internal.yml"

FAKE_KUBECTL = """#!/bin/bash
cat "$FAKE_SECRET"
"""


def secret_json(values):
    data = {k: base64.b64encode(v.encode()).decode() for k, v in values.items()}
    return json.dumps({"kind": "Secret", "data": data})


@pytest.fixture
def check(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    kubectl = bin_dir / "kubectl"
    kubectl.write_text(FAKE_KUBECTL)
    kubectl.chmod(kubectl.stat().st_mode | stat.S_IEXEC)

    def run(values):
        secret = tmp_path / "secret.json"
        secret.write_text(secret_json(values))
        env = {
            "PATH": f"{bin_dir}:/usr/bin:/bin",
            "FAKE_SECRET": str(secret),
            "HOME": str(tmp_path),
        }
        return subprocess.run(
            [str(SCRIPT), "release"],
            check=False,
            env=env,
            capture_output=True,
            text=True,
        )

    return run


def assert_no_value(result):
    output = result.stdout + result.stderr
    for value in EXPECTED.values():
        for line in value.split("\n"):
            if len(line) >= 4:
                assert line not in output


def test_equal_values_pass(check):
    result = check(dict(EXPECTED))
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("identical") == len(EXPECTED)
    assert_no_value(result)


@pytest.mark.parametrize("key", sorted(EXPECTED))
def test_one_different_byte_fails(check, key):
    values = dict(EXPECTED)
    values[key] = values[key][:-1] + "X"
    result = check(values)
    assert result.returncode == 1
    assert key in result.stdout
    assert_no_value(result)


def test_a_trailing_newline_is_a_difference(check):
    values = dict(EXPECTED)
    values["octal"] += "\n"
    assert check(values).returncode == 1


def test_a_missing_key_fails(check):
    values = dict(EXPECTED)
    del values["flag"]
    values["other"] = "VALUE-OTHER"
    result = check(values)
    assert result.returncode == 1
    assert "no key flag" in result.stdout
    assert_no_value(result)


def test_an_extra_key_fails(check):
    result = check({**EXPECTED, "other": "VALUE-OTHER"})
    assert result.returncode == 1
    assert "VALUE-OTHER" not in result.stdout + result.stderr


def deployed_block(job):
    """The values block of a job of internal.yml, its toJSON expression evaluated."""
    block = yaml.safe_load(INTERNAL.read_text())["jobs"][job]["secrets"]["values"]

    def to_json(match):
        return json.dumps(match.group(1).replace("''", "'"))

    return yaml.safe_load(re.sub(r"\$\{\{ toJSON\('(.*)'\) \}\}", to_json, block))


@pytest.mark.parametrize("job", ["service-deploy", "service-pipeline"])
def test_the_fake_block_of_internal_yml_is_the_expected_secret(job):
    assert deployed_block(job) == {"secret": EXPECTED}
