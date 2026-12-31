"""helm-setup hides the address of the cluster in the logs of the job."""

import os
import subprocess
from pathlib import Path

import yaml

ACTION = Path(__file__).parent / "action.yml"


def write_kubeconfig(tmp_path: Path, servers: str) -> subprocess.CompletedProcess:
    """Run the step with a fake kubectl and a fake resolver."""
    steps = yaml.safe_load(ACTION.read_text())["runs"]["steps"]
    script = next(s["run"] for s in steps if s["name"] == "Write the kubeconfig")
    tools = tmp_path / "bin"
    tools.mkdir()
    for name, body in {
        "kubectl": f'printf "%s" "{servers}"',
        "getent": '[ "$2" = api.example.test ] || exit 2\n'
        "echo '192.0.2.7 STREAM api'\necho '192.0.2.7 DGRAM'",
    }.items():
        (tools / name).write_text(f"#!/bin/bash\n{body}\n")
        (tools / name).chmod(0o755)
    return subprocess.run(
        ["bash", "-c", script],
        check=False,
        capture_output=True,
        text=True,
        env={
            "PATH": f"{tools}:{os.environ['PATH']}",
            "RUNNER_TEMP": str(tmp_path),
            "GITHUB_ENV": str(tmp_path / "env"),
            "KUBECONFIG_CONTENT": "content",
        },
    )


def masks(result: subprocess.CompletedProcess) -> list[str]:
    assert result.returncode == 0, result.stderr
    assert all(line.startswith("::add-mask::") for line in result.stdout.splitlines())
    return [line.removeprefix("::add-mask::") for line in result.stdout.splitlines()]


def test_an_address_is_masked_without_its_port(tmp_path):
    result = write_kubeconfig(tmp_path, "https://192.0.2.1:6443")
    assert masks(result) == ["192.0.2.1"]


def test_a_name_is_masked_with_the_addresses_behind_it(tmp_path):
    result = write_kubeconfig(tmp_path, "https://api.example.test:6443/path")
    assert masks(result) == ["api.example.test", "192.0.2.7"]


def test_every_cluster_and_ipv6_are_masked(tmp_path):
    result = write_kubeconfig(tmp_path, "https://[2001:db8::1]:6443 https://192.0.2.1")
    assert masks(result) == ["2001:db8::1", "192.0.2.1"]


def test_the_kubeconfig_is_still_written_and_exported(tmp_path):
    masks(write_kubeconfig(tmp_path, "https://192.0.2.1:6443"))
    file = tmp_path / "kubeconfig"
    assert file.read_text() == "content\n"
    assert file.stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "env").read_text() == f"KUBECONFIG={file}\n"
