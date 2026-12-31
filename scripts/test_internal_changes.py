"""Tests of scripts/internal_changes.py."""

from pathlib import Path

import internal_changes
import yaml

PIPELINE = """\
on:
  workflow_call:
jobs:
  ci:
    uses: ./.github/workflows/zephyr-ci.yml
"""
WORKFLOW = """\
on:
  workflow_call:
jobs:
  build:
    runs-on: x
    steps:
      - uses: $/zephyr/build
"""
ACTION = """\
runs:
  using: composite
  steps:
    - uses: $/ci/common
    - run: echo
      shell: bash
"""
DEPLOY = """\
on:
  workflow_call:
jobs:
  deploy:
    runs-on: x
    steps:
      - run: echo
"""


def gate(name: str) -> str:
    return f"contains(fromJSON(needs.changes.outputs.run), '{name}')"


INTERNAL = {
    "on": {"pull_request": None},
    "jobs": {
        "lint": {"runs-on": "x", "steps": [{"run": "echo"}]},
        "changes": {"runs-on": "x", "steps": [{"run": "echo"}]},
        "zephyr-app": {
            "needs": "changes",
            "if": gate("zephyr-app"),
            "uses": "./.github/workflows/pipeline-zephyr.yml",
            "with": {"working-directory": "zephyr/fixtures/app", "board": "zest"},
        },
        "zephyr-driver": {
            "needs": "changes",
            "if": gate("zephyr-driver"),
            "uses": "./.github/workflows/pipeline-zephyr.yml",
            "with": {"working-directory": "zephyr/fixtures/driver"},
        },
        "service-deploy": {
            "needs": "changes",
            "if": gate("service-deploy"),
            "uses": "./.github/workflows/deploy-helm.yml",
            "with": {"chart": "deploy/fixtures/service/helm"},
        },
        "service-cleanup": {
            "needs": ["changes", "service-deploy"],
            "if": f"always() && {gate('service-cleanup')}",
            "runs-on": "x",
            "steps": [{"uses": "./deploy/helm-setup"}, {"run": "echo"}],
        },
        "internal": {
            "if": "always()",
            "needs": [
                "lint",
                "changes",
                "zephyr-app",
                "zephyr-driver",
                "service-deploy",
                "service-cleanup",
            ],
            "runs-on": "x",
            "steps": [{"run": "echo"}],
        },
    },
}


def make_repo(tmp_path: Path, internal: dict = INTERNAL) -> Path:
    files = {
        ".github/workflows/internal.yml": yaml.safe_dump(internal, sort_keys=False),
        ".github/workflows/pipeline-zephyr.yml": PIPELINE,
        ".github/workflows/zephyr-ci.yml": WORKFLOW,
        ".github/workflows/deploy-helm.yml": DEPLOY,
        "zephyr/build/action.yml": ACTION,
        "ci/common/action.yml": "runs:\n  using: composite\n  steps: []\n",
        "zephyr/fixtures/app/west.yml": "",
        "zephyr/fixtures/driver/west.yml": "",
        "deploy/fixtures/service/helm/Chart.yaml": "",
        "deploy/helm-setup/action.yml": "runs:\n  using: composite\n  steps: []\n",
    }
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return tmp_path


def select(
    root: Path,
    changed: list[str],
    event: str = "pull_request",
    base: dict | None = None,
) -> list[str]:
    return internal_changes.select(root, changed, event, base)


def copy_of_internal() -> dict:
    return yaml.safe_load(yaml.safe_dump(INTERNAL))


ALL = ["service-cleanup", "service-deploy", "zephyr-app", "zephyr-driver"]


def test_docs_only_run_no_gated_job(tmp_path):
    assert select(make_repo(tmp_path), ["docs/REF-001_catalogue.md", "README.md"]) == []


def test_a_fixture_runs_only_its_job(tmp_path):
    assert select(make_repo(tmp_path), ["zephyr/fixtures/driver/src/main.c"]) == [
        "zephyr-driver"
    ]


def test_a_with_value_that_is_not_a_path_matches_nothing(tmp_path):
    assert select(make_repo(tmp_path), ["zest"]) == []


def test_a_workflow_runs_every_job_that_calls_it(tmp_path):
    changed = [".github/workflows/zephyr-ci.yml"]
    assert select(make_repo(tmp_path), changed) == ["zephyr-app", "zephyr-driver"]


def test_an_action_called_through_another_action_is_followed(tmp_path):
    changed = ["ci/common/action.yml"]
    assert select(make_repo(tmp_path), changed) == ["zephyr-app", "zephyr-driver"]


def test_a_job_drags_the_jobs_it_is_linked_to_by_needs(tmp_path):
    # helm-setup is only used by service-cleanup, which needs service-deploy.
    assert select(make_repo(tmp_path), ["deploy/helm-setup/action.yml"]) == [
        "service-cleanup",
        "service-deploy",
    ]


YML = ".github/workflows/internal.yml"


def test_internal_yml_without_its_base_runs_everything(tmp_path):
    assert select(make_repo(tmp_path), [YML]) == ALL


def test_a_comment_in_internal_yml_runs_no_gated_job(tmp_path):
    assert select(make_repo(tmp_path), [YML], base=copy_of_internal()) == []


def test_a_changed_job_of_internal_yml_runs_alone(tmp_path):
    base = copy_of_internal()
    base["jobs"]["zephyr-app"]["with"]["board"] = "other"
    assert select(make_repo(tmp_path), [YML], base=base) == ["zephyr-app"]


def test_a_new_job_of_internal_yml_runs_with_the_jobs_it_needs(tmp_path):
    base = copy_of_internal()
    del base["jobs"]["service-cleanup"]
    assert select(make_repo(tmp_path), [YML], base=base) == [
        "service-cleanup",
        "service-deploy",
    ]


def test_the_other_changed_files_still_count(tmp_path):
    base = copy_of_internal()
    base["jobs"]["zephyr-app"]["with"]["board"] = "other"
    changed = [YML, "zephyr/fixtures/driver/west.yml"]
    assert select(make_repo(tmp_path), changed, base=base) == [
        "zephyr-app",
        "zephyr-driver",
    ]


def test_a_change_outside_the_gated_jobs_that_can_affect_them_runs_everything(
    tmp_path,
):
    root = make_repo(tmp_path)
    for key, value in (("permissions", {"contents": "read"}), ("env", {"A": "b"})):
        assert select(root, [YML], base={**copy_of_internal(), key: value}) == ALL
    base = copy_of_internal()
    base["jobs"]["changes"]["steps"] = [{"run": "other"}]
    assert select(root, [YML], base=base) == ALL


def test_a_change_of_a_job_without_gate_runs_no_gated_job(tmp_path):
    base = copy_of_internal()
    base["jobs"]["lint"]["steps"] = [{"run": "other"}]
    assert select(make_repo(tmp_path), [YML], base=base) == []


def test_outside_a_pull_request_everything_runs(tmp_path):
    for event in ("push", "schedule", "workflow_dispatch"):
        assert select(make_repo(tmp_path), [], event) == ALL


def test_check_accepts_a_consistent_internal_yml(tmp_path):
    assert internal_changes.check(make_repo(tmp_path)) == []


def test_check_requires_internal_to_need_every_job(tmp_path):
    internal = yaml.safe_load(yaml.safe_dump(INTERNAL))
    internal["jobs"]["internal"]["needs"].remove("zephyr-driver")
    internal["jobs"]["internal"]["needs"].remove("changes")
    errors = internal_changes.check(make_repo(tmp_path, internal))
    assert any("zephyr-driver" in e and "internal" in e for e in errors)
    assert any("changes" in e and "internal" in e for e in errors)


def test_check_refuses_a_gate_on_another_job_name(tmp_path):
    internal = yaml.safe_load(yaml.safe_dump(INTERNAL))
    internal["jobs"]["zephyr-driver"]["if"] = gate("zephyr-app")
    errors = internal_changes.check(make_repo(tmp_path, internal))
    assert any("zephyr-driver" in e and "gate" in e for e in errors)


def test_check_requires_a_gated_job_to_need_changes(tmp_path):
    internal = yaml.safe_load(yaml.safe_dump(INTERNAL))
    internal["jobs"]["zephyr-driver"].pop("needs")
    errors = internal_changes.check(make_repo(tmp_path, internal))
    assert any("zephyr-driver" in e and "needs changes" in e for e in errors)


def test_check_accepts_a_job_that_runs_after_internal(tmp_path):
    internal = yaml.safe_load(yaml.safe_dump(INTERNAL))
    internal["jobs"]["release"] = {"needs": ["internal"], "runs-on": "x"}
    assert internal_changes.check(make_repo(tmp_path, internal)) == []
