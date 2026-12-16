#!/usr/bin/env bash
# charset-normalizer -- built for the printer's CPython, into its site-packages.
set -euo pipefail
. ./bin/common.sh
. pkgs/lib.sh

pkg_begin python-charset-normalizer || exit 0
pkg_toolchain
pkg_deps
pkg_buildpython
pkg_pytarget
pkg_unpack "$(pypkg_tgz charset-normalizer)"
pkg_pywheel charset-normalizer
pkg_ship "lib/python$PY_MM/site-packages"
pkg_end
