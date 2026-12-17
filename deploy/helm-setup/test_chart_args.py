"""Tests of chart-args.sh and of the helm-setup, helm-template and helm-upgrade actions.

The scripts run with bash, a fake yq (PyYAML) and a fake helm that notes its
arguments. Nothing here needs a cluster or the network.
"""

import json
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

DEPLOY = Path(__file__).resolve().parent.parent
SCRIPT = DEPLOY / "helm-setup" / "chart-args.sh"

FAKE_YQ = """#!{python}
import json
import sys

import yaml
from yaml.nodes import MappingNode, ScalarNode, SequenceNode

NULL = "tag:yaml.org,2002:null"
REPORT = '[.. | select(tag == "!!null") | {{"path": path, "text": to_yaml}}]'


def nulls(node, path):
    # Mimics the yq expression of chart-args.sh: path and source text of each null.
    if isinstance(node, ScalarNode) and node.tag == NULL:
        yield {{"path": path, "text": node.value + "\\n"}}
    elif isinstance(node, MappingNode):
        for key, value in node.value:
            yield from nulls(value, path + [key.value])
    elif isinstance(node, SequenceNode):
        for index, item in enumerate(node.value):
            yield from nulls(item, path + [index])


args = sys.argv[1:]
text = sys.stdin.read()
try:
    if args == ["-o=json"]:
        documents = list(yaml.safe_load_all(text)) or [None]
        for document in documents:
            print(json.dumps(document))
    elif args == ["-o=json", "-I0", REPORT]:
        node = yaml.compose(text)
        print(json.dumps(list(nulls(node, [])) if node else []))
    else:
        sys.stderr.write("fake yq: unexpected arguments %r\\n" % args)
        sys.exit(2)
except yaml.YAMLError:
    # Like the real yq, quote the document in the error.
    sys.stderr.write("Error: bad document %r\\n" % text)
    sys.exit(1)
"""

FAKE_HELM = """#!/bin/bash
printf '%s\\n' "$@" > "$HELM_LOG"
printf '%s' "${{FAKE_HELM_OUT:-}}"
[ -z "${{FAKE_HELM_WARN:-}}" ] || echo "$FAKE_HELM_WARN" >&2
if [ -n "${{FAKE_HELM_FAIL:-}}" ]; then
  echo "$FAKE_HELM_FAIL" >&2
  exit 1
fi
"""


@pytest.fixture
def sandbox(tmp_path):
    """Return the environment shared by all tests: fake binaries and RUNNER_TEMP."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (
        ("yq", FAKE_YQ.format(python=sys.executable)),
        ("helm", FAKE_HELM.format()),
    ):
        path = bin_dir / name
        path.write_text(body)
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
    runner_temp = tmp_path / "runner"
    runner_temp.mkdir()
    return {
        "PATH": f"{bin_dir}:/usr/bin:/bin",
        "RUNNER_TEMP": str(runner_temp),
        "HELM_LOG": str(tmp_path / "helm.log"),
        "HOME": str(tmp_path),
    }


def run_bash(sandbox, script, **env):
    """Run a bash script with the sandbox environment plus env; return the result."""
    full = {**sandbox, **{k: v for k, v in env.items() if v is not None}}
    return subprocess.run(
        ["bash", "-c", script], env=full, capture_output=True, text=True, check=False
    )


def chart_run(sandbox, suffix="", **env):
    """Source chart-args.sh, call chart_args and print CHART_ARGS one per line."""
    script = (
        f'set -euo pipefail; source "{SCRIPT}"; chart_args; '
        f'printf "%s\\n" "${{CHART_ARGS[@]}}"{suffix}'
    )
    return run_bash(sandbox, script, **env)


@pytest.fixture
def args(sandbox):
    def _args(**env):
        result = chart_run(sandbox, **env)
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout.splitlines()

    return _args


def errors(result):
    return [line for line in result.stdout.splitlines() if line.startswith("::error")]


def masks(result):
    return [
        line.removeprefix("::add-mask::")
        for line in result.stdout.splitlines()
        if line.startswith("::add-mask::")
    ]


SECRET_BLOCK = json.dumps(
    {
        "secret": {
            "A": "abcdef",
            "B": "line one\nline two",
            "C": "50%\r",
            "D": "abc",
            "E": "",
        }
    }
)


# chart_args: options ---------------------------------------------------------


def test_local_chart(args):
    assert args(CHART="helm", IMAGE_TAG="sha-1") == [
        "helm",
        "--set-string",
        "image.tag=sha-1",
    ]


def test_remote_chart(args):
    assert args(
        CHART="loki",
        CHART_REPOSITORY="https://x.org",
        CHART_VERSION="1.2.3",
        VALUES_FILE="values.yaml",
    ) == [
        "loki",
        "--repo",
        "https://x.org",
        "--version",
        "1.2.3",
        "--values",
        "values.yaml",
    ]


@pytest.mark.parametrize("kind", ["directory", "file"])
def test_remote_chart_shadowed_by_a_local_path_is_refused(sandbox, tmp_path, kind):
    # Helm 3 takes a local path named like the chart before --repo and ignores
    # --version, without a message: the check and the deployment would both
    # render the wrong chart.
    work = tmp_path / "checkout"
    work.mkdir()
    (work / "loki").mkdir() if kind == "directory" else (work / "loki").write_text("")
    script = (
        f'set -euo pipefail; cd "{work}"; source "{SCRIPT}"; chart_args; '
        'printf "%s\\n" "${CHART_ARGS[@]}"'
    )
    result = run_bash(
        sandbox,
        script,
        CHART="loki",
        CHART_REPOSITORY="https://x.org",
        CHART_VERSION="1.2.3",
    )
    assert result.returncode == 1
    assert len(errors(result)) == 1
    assert "loki" in errors(result)[0] and "chart-repository" in errors(result)[0]
    assert "--repo" not in result.stdout


def test_oci_chart(args):
    assert args(CHART="oci://x.org/c", CHART_VERSION="1.2.3") == [
        "oci://x.org/c",
        "--version",
        "1.2.3",
    ]


def test_image_repository_comes_before_the_tag(args):
    assert args(CHART="helm", IMAGE_REPOSITORY="ghcr.io/o/r", IMAGE_TAG="t") == [
        "helm",
        "--set-string",
        "image.repository=ghcr.io/o/r",
        "--set-string",
        "image.tag=t",
    ]


def test_chart_is_required(sandbox):
    result = chart_run(sandbox)
    assert result.returncode == 1
    assert len(errors(result)) == 1


@pytest.mark.parametrize(
    "env, words",
    [
        ({"CHART": "loki", "CHART_REPOSITORY": "https://x.org"}, "chart-version"),
        ({"CHART": "oci://x.org/c"}, "chart-version"),
        ({"CHART": "helm", "CHART_VERSION": "1.2.3"}, "chart-version"),
        (
            {
                "CHART": "oci://x.org/c",
                "CHART_REPOSITORY": "https://x.org",
                "CHART_VERSION": "1",
            },
            "chart-repository",
        ),
        ({"CHART": "helm", "IMAGE_REPOSITORY": "ghcr.io/o/r"}, "image-tag"),
    ],
)
def test_refusals(sandbox, env, words):
    result = chart_run(sandbox, **env)
    assert result.returncode == 1
    assert len(errors(result)) == 1
    assert words in errors(result)[0]
    assert errors(result)[0].startswith("::error title=helm chart::")


# chart_args: secret block ----------------------------------------------------


def test_secret_values_come_after_the_values_file_and_before_the_image(sandbox):
    suffix = '; cat "${CHART_ARGS[4]}" > "$RUNNER_TEMP/seen"; stat -c %a "${CHART_ARGS[4]}" >> "$RUNNER_TEMP/seen"'
    result = chart_run(
        sandbox,
        suffix=suffix,
        CHART="helm",
        VALUES_FILE="v.yaml",
        VALUES=SECRET_BLOCK,
        IMAGE_TAG="t",
    )
    assert result.returncode == 0, result.stdout
    # masks are printed first, then the options
    lines = [x for x in result.stdout.splitlines() if not x.startswith("::add-mask::")]
    assert lines == [
        "helm",
        "--values",
        "v.yaml",
        "--values",
        lines[4],
        "--set-string",
        "image.tag=t",
    ]
    seen = (Path(sandbox["RUNNER_TEMP"]) / "seen").read_text().splitlines()
    assert json.loads("\n".join(seen[:-1])) == json.loads(SECRET_BLOCK)
    assert seen[-1] == "600"


def test_work_directory_is_private(sandbox):
    result = run_bash(
        sandbox,
        f'set -euo pipefail; source "{SCRIPT}"; chart_args; stat -c %a "$CHART_WORK"',
        CHART="helm",
    )
    assert result.stdout.strip() == "700"


def test_masks_are_printed_before_anything_else(sandbox):
    result = chart_run(sandbox, CHART="helm", VALUES=SECRET_BLOCK)
    assert result.returncode == 0
    assert masks(result) == ["abcdef", "line one", "line two", "50%25%0D"]
    lines = result.stdout.splitlines()
    assert all(line.startswith("::add-mask::") for line in lines[:4])
    assert lines[4] == "helm"


def test_a_percent_sequence_in_a_secret_is_masked_literally(sandbox):
    block = json.dumps({"k": "abc%0Adef"})
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert masks(result) == ["abc%250Adef"]


def test_missing_secret_names_its_key(sandbox):
    block = json.dumps({"oauth": {"clientSecret": None, "other": "VALUE-X"}})
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert len(errors(result)) == 1
    assert "oauth.clientSecret" in errors(result)[0]
    assert "VALUE-X" not in errors(result)[0]
    assert masks(result) == ["VALUE-X"]
    assert "VALUE-X" not in result.stderr


def test_a_null_inside_a_list_names_its_index(sandbox):
    block = json.dumps({"extra": ["ok-value", None]})
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert "extra.1" in errors(result)[0]


@pytest.mark.parametrize("block", ["PLAIN-VALUE", "- PLAIN-VALUE", 'a: "PLAIN-VALUE'])
def test_a_block_that_is_not_a_mapping_is_refused_without_showing_it(sandbox, block):
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert len(errors(result)) == 1
    assert "PLAIN-VALUE" not in result.stdout + result.stderr
    assert "toJSON" in errors(result)[0]


@pytest.mark.parametrize("block", ["", "   \n", "# nothing\n"])
def test_a_blank_block_adds_no_values_option(args, block):
    assert args(CHART="helm", VALUES=block, IMAGE_TAG="t") == [
        "helm",
        "--set-string",
        "image.tag=t",
    ]


@pytest.mark.parametrize("block", ["null", "~", "---\nnull\n", "# c\nnull"])
def test_an_explicit_null_block_is_refused(sandbox, block):
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert len(errors(result)) == 1
    assert "GitHub secret" in errors(result)[0]


def test_an_empty_mapping_is_written_and_passed(sandbox):
    result = chart_run(sandbox, CHART="helm", VALUES="{}")
    assert result.returncode == 0
    assert result.stdout.splitlines()[:2] == ["helm", "--values"]


def test_the_secret_file_is_removed_even_after_a_failure(sandbox):
    result = chart_run(sandbox, suffix="; exit 3", CHART="helm", VALUES=SECRET_BLOCK)
    assert result.returncode == 3
    assert list(Path(sandbox["RUNNER_TEMP"]).iterdir()) == []


def test_the_secret_file_is_removed_after_a_refusal(sandbox):
    block = json.dumps({"a": None, "b": "VALUE-X"})
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert list(Path(sandbox["RUNNER_TEMP"]).iterdir()) == []


# actions -----------------------------------------------------------------------


def load_action(name):
    return yaml.safe_load((DEPLOY / name / "action.yml").read_text())


def find_step(name, step_name):
    for step in load_action(name)["runs"]["steps"]:
        if step["name"] == step_name:
            return step
    raise AssertionError(step_name)


def step_script(name, step_name):
    """Return the run block of the named step of an action."""
    return find_step(name, step_name)["run"]


def run_action(sandbox, name, step_name, **env):
    step = find_step(name, step_name)
    # A literal value of the step's env: wins over the job environment, as on GitHub.
    literals = {k: v for k, v in step.get("env", {}).items() if "${{" not in str(v)}
    return run_bash(
        sandbox,
        step["run"],
        GITHUB_ACTION_PATH=str(DEPLOY / name),
        **{**env, **literals},
    )


def helm_args(sandbox):
    return Path(sandbox["HELM_LOG"]).read_text().splitlines()


def options(argv):
    """Return the options of a helm command as a sorted list of (flag, value) pairs."""
    pairs = []
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                pairs.append((argv[i], argv[i + 1]))
                i += 2
                continue
            pairs.append((argv[i], ""))
        i += 1
    return sorted(pairs)


UPGRADE = "Upgrade the release"
CURRENT_CALLER = {
    "RELEASE": "r",
    "NAMESPACE": "n",
    "CHART": "helm",
    "VALUES_FILE": "v.yaml",
    "IMAGE_REPOSITORY": "i",
    "IMAGE_TAG": "t",
    "TIMEOUT": "5m0s",
    "WITH_IMAGE": "true",
}


def test_upgrade_of_a_current_caller_is_unchanged(sandbox):
    result = run_action(sandbox, "helm-upgrade", UPGRADE, **CURRENT_CALLER)
    assert result.returncode == 0, result.stdout + result.stderr
    argv = helm_args(sandbox)
    assert argv[:3] == ["upgrade", "r", "helm"]
    assert options(argv) == sorted(
        [
            ("--install", ""),
            ("--wait", ""),
            ("--timeout", "5m0s"),
            ("--namespace", "n"),
            ("--create-namespace", ""),
            ("--values", "v.yaml"),
            ("--set-string", "image.repository=i"),
            ("--set-string", "image.tag=t"),
        ]
    )


def test_upgrade_with_image_refuses_an_empty_tag(sandbox):
    env = {**CURRENT_CALLER, "IMAGE_TAG": ""}
    result = run_action(sandbox, "helm-upgrade", UPGRADE, **env)
    assert result.returncode == 1
    assert "::error" in result.stdout
    assert not Path(sandbox["HELM_LOG"]).exists()


def test_upgrade_without_image(sandbox):
    env = {**CURRENT_CALLER, "IMAGE_TAG": "", "WITH_IMAGE": "false"}
    result = run_action(sandbox, "helm-upgrade", UPGRADE, **env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not any("--set-string" in a for a in helm_args(sandbox))


def test_upgrade_without_image_ignores_a_leftover_tag(sandbox):
    env = {**CURRENT_CALLER, "WITH_IMAGE": "false"}
    result = run_action(sandbox, "helm-upgrade", UPGRADE, **env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--set-string" not in helm_args(sandbox)


def test_upgrade_passes_a_remote_chart_and_the_secret_block(sandbox):
    env = {
        "RELEASE": "r",
        "NAMESPACE": "n",
        "CHART": "podinfo",
        "CHART_REPOSITORY": "https://x.org",
        "CHART_VERSION": "6.0.0",
        "VALUES": json.dumps({"k": "SECRET-VALUE"}),
        "TIMEOUT": "5m0s",
        "WITH_IMAGE": "false",
    }
    result = run_action(sandbox, "helm-upgrade", UPGRADE, **env)
    assert result.returncode == 0, result.stdout + result.stderr
    argv = helm_args(sandbox)
    assert argv[:3] == ["upgrade", "r", "podinfo"]
    assert ("--repo", "https://x.org") in options(argv)
    assert ("--version", "6.0.0") in options(argv)
    assert "SECRET-VALUE" not in " ".join(argv)
    assert masks(result) == ["SECRET-VALUE"]


TEMPLATE = "Render the chart"
RENDERED = "kind: Secret\nstringData: {A: VALUE-X}\n---\nkind: Service\n"


def template_env(**extra):
    return {
        "RELEASE": "r",
        "NAMESPACE": "n",
        "CHART": "helm",
        "KUBE_VERSION": "1.29.15",
        **extra,
    }


def test_template_never_prints_the_rendered_chart(sandbox):
    result = run_action(
        sandbox, "helm-template", TEMPLATE, **template_env(FAKE_HELM_OUT=RENDERED)
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "VALUE-X" not in result.stdout + result.stderr
    assert "1 Secret" in result.stdout
    assert "1 Service" in result.stdout
    argv = helm_args(sandbox)
    assert argv[:3] == ["template", "r", "helm"]
    assert ("--namespace", "n") in options(argv)
    assert ("--kube-version", "1.29.15") in options(argv)
    assert "--include-crds" in argv


def test_template_counts_each_kind(sandbox):
    out = "kind: Service\n---\nkind: Service\n---\nkind: 'Deployment'\n"
    result = run_action(
        sandbox, "helm-template", TEMPLATE, **template_env(FAKE_HELM_OUT=out)
    )
    assert "2 Service" in result.stdout
    assert "1 Deployment" in result.stdout


def test_template_shows_the_error_of_helm(sandbox):
    result = run_action(
        sandbox, "helm-template", TEMPLATE, **template_env(FAKE_HELM_FAIL="boom")
    )
    assert result.returncode == 1
    assert "boom" in result.stdout + result.stderr
    assert "::error" in result.stdout


def test_template_error_does_not_leave_files(sandbox):
    run_action(
        sandbox, "helm-template", TEMPLATE, **template_env(FAKE_HELM_FAIL="boom")
    )
    assert list(Path(sandbox["RUNNER_TEMP"]).iterdir()) == []


def test_template_refuses_before_helm(sandbox):
    result = run_action(
        sandbox,
        "helm-template",
        TEMPLATE,
        **template_env(CHART_REPOSITORY="https://x.org"),
    )
    assert result.returncode == 1
    assert not Path(sandbox["HELM_LOG"]).exists()


def test_template_renders_for_the_kubernetes_version_of_helm_setup():
    kube = load_action("helm-template")["inputs"]["kube-version"]["default"]
    kubectl = load_action("helm-setup")["inputs"]["kubectl-version"]["default"]
    assert kubectl == f"v{kube}"


# helm-setup ----------------------------------------------------------------------


def test_setup_cluster_access_defaults_to_true_and_kubeconfig_is_optional():
    inputs = load_action("helm-setup")["inputs"]
    assert inputs["cluster-access"]["default"] == "true"
    assert inputs["kubeconfig"]["required"] is False
    assert inputs["kubeconfig"]["default"] == ""
    assert inputs["yq-version"]["default"].startswith("v4.")


def test_setup_installs_kubectl_and_writes_the_kubeconfig_only_with_cluster_access():
    steps = load_action("helm-setup")["runs"]["steps"]
    for step in steps:
        needs_cluster = "kubectl" in step["run"] or "KUBECONFIG" in step["run"]
        if needs_cluster:
            assert step["if"] == "inputs.cluster-access == 'true'", step["name"]
        else:
            assert "if" not in step, step["name"]


def test_setup_refuses_an_empty_kubeconfig_with_cluster_access(sandbox):
    result = run_action(
        sandbox,
        "helm-setup",
        "Write the kubeconfig",
        KUBECONFIG_CONTENT="",
        GITHUB_ENV="/dev/null",
    )
    assert result.returncode == 1
    assert "::error" in result.stdout


def test_setup_pins_the_yq_sums_and_compares_them_with_the_release():
    script = step_script("helm-setup", "Install yq")
    assert script.count("sha256sum") >= 1
    assert "checksums_hashes_order" in script
    version = load_action("helm-setup")["inputs"]["yq-version"]["default"]
    assert f"{version}/amd64" in script
    assert f"{version}/arm64" in script


# review round 1 -----------------------------------------------------------------


def test_a_number_is_refused_by_key_after_the_masks(sandbox):
    result = chart_run(
        sandbox, CHART="helm", VALUES="f: 483920\nname: visible-name\nflag: true\n"
    )
    assert result.returncode == 1
    assert masks(result) == ["visible-name"]
    assert len(errors(result)) == 1
    assert "The value of f is a number" in errors(result)[0]
    assert "toJSON" in errors(result)[0]
    assert "483920" not in result.stdout + result.stderr


def test_a_number_in_a_list_names_its_index(sandbox):
    result = chart_run(sandbox, CHART="helm", VALUES="a: [text-value, 7]\n")
    assert result.returncode == 1
    assert "a.1" in errors(result)[0]


def test_booleans_are_accepted(args):
    assert args(CHART="helm", VALUES="enabled: true\n")[:2] == ["helm", "--values"]


@pytest.mark.parametrize(
    "block, where",
    [
        ("password:\n", "at the top level"),
        ("password: {hunter2secret}\n", "under password "),
        ("{hunter2secret}\n", "at the top level"),
    ],
)
def test_an_implicit_null_names_only_its_parent(sandbox, block, where):
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert len(errors(result)) == 1
    assert where in errors(result)[0]
    assert "hunter2secret" not in "".join(errors(result))
    assert "The value of" not in errors(result)[0]


def test_an_implicit_null_in_a_table_names_the_table(sandbox):
    result = chart_run(
        sandbox, CHART="helm", VALUES="db:\n  inner:\n    secret: {hunter2secret}\n"
    )
    assert "under db.inner.secret " in errors(result)[0]
    assert "db.secret" not in errors(result)[0]
    assert "hunter2secret" not in errors(result)[0]


def test_an_explicit_null_keeps_its_full_key(sandbox):
    result = chart_run(sandbox, CHART="helm", VALUES='{"db": {"password": null}}')
    assert "The value of db.password is null" in errors(result)[0]


@pytest.mark.parametrize(
    "block",
    ["SECRETVALUE\n---\na: bcdef\n", "a: bcdef\n---\nb: cdefg\n", "a: bcdef\n---\n"],
)
def test_more_than_one_document_is_refused(sandbox, block):
    result = chart_run(sandbox, CHART="helm", VALUES=block)
    assert result.returncode == 1
    assert "one YAML document" in errors(result)[0]
    assert "SECRETVALUE" not in result.stdout + result.stderr


def test_a_leading_document_marker_is_fine(args):
    lines = args(CHART="helm", VALUES="---\na: bcdef\n")
    assert [x for x in lines if not x.startswith("::add-mask::")][:2] == [
        "helm",
        "--values",
    ]


def test_a_missing_yq_has_its_own_message(sandbox):
    # PATH without the fake bin directory: jq and bash only.
    only = Path(sandbox["RUNNER_TEMP"]).parent / "only"
    only.mkdir()
    for name in ("bash", "jq", "mktemp", "rm", "sed", "grep", "sort", "cat"):
        (only / name).symlink_to(Path("/usr/bin") / name)
    result = chart_run({**sandbox, "PATH": str(only)}, CHART="helm", VALUES="a: bcdef")
    assert result.returncode == 1
    assert "run deploy/helm-setup" in errors(result)[0]


def test_the_invalid_yaml_message_shows_a_mapping(sandbox):
    result = chart_run(sandbox, CHART="helm", VALUES='a: "bcdef')
    assert "password: ${{ toJSON(secrets.X) }}" in errors(result)[0]


def test_the_fake_yq_quotes_its_input_so_a_leaked_stderr_would_show(sandbox):
    result = run_bash(
        sandbox,
        "echo 'a: \"PLAIN-VALUE' | yq -o=json",
    )
    assert "PLAIN-VALUE" in result.stderr


def test_the_fake_yq_needs_json_output(sandbox):
    result = run_bash(sandbox, "echo 'a: b' | yq")
    assert result.returncode == 2


# with-image and cluster-access are exactly true or false ------------------------


@pytest.mark.parametrize("value", ["True", "yes", "", "1", "false "])
def test_upgrade_refuses_a_with_image_that_is_not_a_boolean(sandbox, value):
    env = {**CURRENT_CALLER, "WITH_IMAGE": value}
    result = run_action(sandbox, "helm-upgrade", UPGRADE, **env)
    assert result.returncode == 1
    assert "with-image" in result.stdout
    assert not Path(sandbox["HELM_LOG"]).exists()


@pytest.mark.parametrize("value", ["True", "yes", "", "flase"])
def test_setup_refuses_a_cluster_access_that_is_not_a_boolean(sandbox, value):
    result = run_action(sandbox, "helm-setup", "Check the inputs", CLUSTER_ACCESS=value)
    assert result.returncode == 1
    assert "cluster-access" in result.stdout


@pytest.mark.parametrize("value", ["true", "false"])
def test_setup_accepts_a_boolean_cluster_access(sandbox, value):
    result = run_action(sandbox, "helm-setup", "Check the inputs", CLUSTER_ACCESS=value)
    assert result.returncode == 0


def test_setup_checks_the_inputs_before_any_install():
    steps = load_action("helm-setup")["runs"]["steps"]
    assert steps[0]["name"] == "Check the inputs"


# helm-template ---------------------------------------------------------------------


def test_template_ignores_an_image_repository_of_the_job_environment(sandbox):
    result = run_action(
        sandbox,
        "helm-template",
        TEMPLATE,
        **template_env(IMAGE_REPOSITORY="ghcr.io/o/r", FAKE_HELM_OUT="kind: Service\n"),
    )
    assert result.returncode == 0, result.stdout
    assert "--set-string" not in helm_args(sandbox)


def test_template_shows_the_warnings_of_helm_on_success(sandbox):
    result = run_action(
        sandbox,
        "helm-template",
        TEMPLATE,
        **template_env(
            FAKE_HELM_OUT="kind: Service\n", FAKE_HELM_WARN="WARNING: deprecated"
        ),
    )
    assert result.returncode == 0
    assert "WARNING: deprecated" in result.stdout + result.stderr


def test_template_never_prints_a_partial_rendering_on_failure(sandbox):
    result = run_action(
        sandbox,
        "helm-template",
        TEMPLATE,
        **template_env(FAKE_HELM_OUT=RENDERED, FAKE_HELM_FAIL="boom"),
    )
    assert result.returncode == 1
    assert "boom" in result.stdout + result.stderr
    assert "VALUE-X" not in result.stdout + result.stderr


def test_the_chart_input_is_described_the_same_in_template_and_upgrade():
    template = load_action("helm-template")["inputs"]["chart"]["description"]
    upgrade = load_action("helm-upgrade")["inputs"]["chart"]["description"]
    assert template == upgrade


def install_packages(tmp_path, apt_get):
    """Run the package step with a PATH that has no curl, a fake apt-get and an instant sleep."""
    bin_dir = tmp_path / "packages-bin"
    bin_dir.mkdir()
    for tool in ("bash", "timeout"):
        (bin_dir / tool).symlink_to(shutil.which(tool))
    log = tmp_path / "apt.log"
    for tool, body in {
        "apt-get": f'echo "$*" >> {log}\ncount=$(($(wc -l < {log})))\n{apt_get}',
        "sleep": "exit 0",
    }.items():
        (bin_dir / tool).write_text(f"#!/bin/bash\n{body}\n")
        (bin_dir / tool).chmod(0o755)
    (bin_dir / "wc").symlink_to(shutil.which("wc"))
    result = subprocess.run(
        [
            "bash",
            "-euo",
            "pipefail",
            "-c",
            step_script("helm-setup", "Install system packages"),
        ],
        check=False,
        env={"PATH": str(bin_dir)},
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result, log.read_text().splitlines()


def test_setup_retries_the_package_download(tmp_path):
    result, calls = install_packages(tmp_path, '[ "$count" -gt 2 ] || exit 124')
    assert result.returncode == 0, result.stdout + result.stderr
    assert [call.split()[0] for call in calls] == [
        "update",
        "update",
        "update",
        "install",
        "install",
    ]
    assert "--download-only" in calls[3] and "--download-only" not in calls[4]


def test_setup_gives_up_after_three_package_downloads(tmp_path):
    result, calls = install_packages(tmp_path, "exit 124")
    assert result.returncode == 1
    assert len(calls) == 3
    assert "::error title=helm-setup::" in result.stdout


def test_setup_bounds_every_network_command():
    for step in load_action("helm-setup")["runs"]["steps"]:
        for line in step["run"].splitlines():
            if "curl -" in line:
                options = (
                    "--retry 3 --retry-all-errors --connect-timeout 20 --max-time 180"
                )
                assert options in line, line
            if "apt-get update" in line or "--download-only" in line:
                assert "timeout" in line, line
