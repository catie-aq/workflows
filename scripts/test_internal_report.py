"""Tests of scripts/internal_report.py (pure functions, no network)."""

import internal_report

LOG = """\
2026-12-09T15:16:23.1000000Z ##[group]Run west build
2026-12-09T15:16:23.2000000Z \x1b[36;1mwest build .\x1b[0m
2026-12-09T15:16:23.3000000Z ##[endgroup]
2026-12-09T15:16:23.4000000Z CMake Error at FindZephyr-sdk.cmake:160 (find_package):
2026-12-09T15:16:23.5000000Z   Could not find a package configuration file provided by "Zephyr-sdk"
2026-12-09T15:16:23.6000000Z
2026-12-09T15:16:23.7000000Z ##[error]Process completed with exit code 1.
2026-12-09T15:16:23.8000000Z Post job cleanup.
"""


def test_excerpt_keeps_the_lines_before_the_error():
    lines = internal_report.excerpt(LOG)
    assert lines[-2:] == [
        "CMake Error at FindZephyr-sdk.cmake:160 (find_package):",
        '  Could not find a package configuration file provided by "Zephyr-sdk"',
    ]
    assert not any(line.startswith("##[") or "\x1b" in line for line in lines)
    assert "Post job cleanup." not in lines


def test_excerpt_is_limited():
    log = "\n".join(f"line {i}" for i in range(50)) + "\n##[error]boom"
    assert internal_report.excerpt(log, limit=3) == ["line 47", "line 48", "line 49"]


def test_jobs_of_matches_the_section_and_its_nested_jobs():
    jobs = [
        {"name": "lint"},
        {"name": "zephyr-driver / driver / build"},
        {"name": "zephyr-driver-x"},
    ]
    assert internal_report.jobs_of("zephyr-driver", jobs) == [
        {"name": "zephyr-driver / driver / build"}
    ]
    assert internal_report.jobs_of("lint", jobs) == [{"name": "lint"}]


def test_render_all_green_with_skipped_jobs():
    needs = {"lint": {"result": "success"}, "service-delivery": {"result": "skipped"}}
    report, failed = internal_report.render(needs, {}, "https://run")
    assert failed == []
    assert "✅ All sections passed" in report
    assert "What went wrong" not in report


def test_render_explains_each_failure():
    needs = {"lint": {"result": "success"}, "zephyr-driver": {"result": "failure"}}
    details = {
        "zephyr-driver": [
            {
                "name": "zephyr-driver / driver / build",
                "url": "https://job",
                "step": "Write the test manifest",
                "annotations": [
                    {"title": "zephyr-manifest", "message": "No zephyr/module.yml"}
                ],
                "excerpt": ["some log line"],
            }
        ]
    }
    report, failed = internal_report.render(needs, details, "https://run")
    assert failed == ["zephyr-driver"]
    assert "❌ 1 section(s) failed" in report
    assert (
        "**[`zephyr-driver / driver / build`](https://job)**, step *Write the test manifest*"
        in report
    )
    assert "- `zephyr-manifest`: No zephyr/module.yml" in report
    assert "some log line" in report


def test_excerpt_skips_the_script_echo_of_the_step():
    log = "##[group]Run set -euo pipefail\nset -euo pipefail\nshell: sh -e {0}\n##[endgroup]\nset: Illegal option -o pipefail\n##[error]Process completed with exit code 2."
    assert internal_report.excerpt(log) == ["set: Illegal option -o pipefail"]
