Tree ignored by colcon (`COLCON_IGNORE`). `broken_pkg/package.xml` is invalid on
purpose (no `<version>`): the setup, lint and build actions must not read it.
rosdep alone would (`rosdep install --from-paths` does not honour
`COLCON_IGNORE`), so the setup action looks for packages with colcon.
