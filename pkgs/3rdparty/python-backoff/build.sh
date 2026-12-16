#!/usr/bin/env bash
# backoff -- built for the printer's CPython, into its site-packages.
set -euo pipefail
. ./bin/common.sh
. pkgs/lib.sh

pkg_begin python-backoff || exit 0
pkg_toolchain
pkg_deps
pkg_buildpython
pkg_pytarget
pkg_unpack "$(pypkg_tgz backoff)"
pkg_pywheel backoff
pkg_ship "lib/python$PY_MM/site-packages"
pkg_end
