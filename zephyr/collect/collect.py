"""Gather the firmware files of a Zephyr build, named for a release.

With sysbuild, the images are the domains of <build>/domains.yaml; without it,
the build directory holds the only image, named after the application. An image
gives its signed files if it has any, its unsigned ones otherwise.

Environment:
  BUILD_DIR      build directory of west build
  APPLICATION    directory of the application
  VERSION        version being released (vX.Y.Z)
  RUNNER_TEMP    where the directory of the files is made
  GITHUB_OUTPUT  gets files=<directory>
"""

import os
import shutil
from pathlib import Path

import yaml


def fail(message: str) -> None:
    raise SystemExit(f"::error title=zephyr-collect::{message}")


def images(build: Path, application: str) -> list[tuple[str, Path]]:
    """Name and build directory of each image of the build."""
    domains = build / "domains.yaml"
    if not domains.is_file():
        return [(Path(application).resolve().name, build)]
    return [
        (domain["name"], Path(domain["build_dir"]))
        for domain in yaml.safe_load(domains.read_text())["domains"]
    ]


def firmware(directory: Path) -> list[Path]:
    for stem in ("zephyr.signed", "zephyr"):
        paths = [directory / "zephyr" / f"{stem}.{ext}" for ext in ("hex", "bin")]
        if found := [path for path in paths if path.is_file()]:
            return found
    return []


def collect(build: Path, application: str, version: str, target: Path) -> list[str]:
    """Copy the firmware files of `build` to `target` and return their names."""
    sources: list[tuple[str, Path]] = []
    for name, directory in images(build, application):
        found = firmware(directory)
        if not found:
            fail(f"No firmware file (.hex or .bin) for image '{name}' in {directory}.")
        # zephyr.signed.hex becomes <name>_<version>.signed.hex
        sources += [
            (f"{name}_{version}{path.name.removeprefix('zephyr')}", path)
            for path in found
        ]
    sources += [
        (f"{path.stem}_{version}{path.suffix}", path)
        for path in sorted(build.glob("merged_*.hex"))
    ]

    named: dict[str, Path] = {}
    for name, path in sources:
        if name in named:
            fail(f"Two files would be named {name}: {named[name]} and {path}.")
        named[name] = path

    # A rerun must not keep the files of a former run.
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    for name, path in named.items():
        shutil.copyfile(path, target / name)
    return sorted(named)


def main() -> None:
    target = Path(os.environ["RUNNER_TEMP"]) / "zephyr-release"
    names = collect(
        Path(os.environ["BUILD_DIR"]),
        os.environ["APPLICATION"],
        os.environ["VERSION"],
        target,
    )
    print("\n".join(names))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        output.write(f"files={target}\n")


if __name__ == "__main__":
    main()
