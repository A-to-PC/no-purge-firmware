#!/usr/bin/env bash
# urllib3 -- built for the printer's CPython, into its site-packages.
set -euo pipefail
. ./bin/common.sh
. pkgs/lib.sh

pkg_begin python-urllib3 || exit 0
pkg_toolchain
pkg_deps
pkg_buildpython
pkg_pytarget
pkg_unpack "$(pypkg_tgz urllib3)"
pkg_pywheel urllib3
pkg_ship "lib/python$PY_MM/site-packages"
pkg_end
