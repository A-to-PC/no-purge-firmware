#!/bin/sh
# The Obico link tool on the printer's own python. See anvil-obico.py.
#
# A shell in front for the one thing python cannot do for itself: pick the
# interpreter. FF_PYTHON comes from anvil-env.sh, as for every service here.
MODDIR=/usr/data/anvil
[ -f $MODDIR/anvil-env.sh ] && . $MODDIR/anvil-env.sh
exec "${FF_PYTHON:-$MODDIR/bin/python3.13}" "$MODDIR/bin/anvil-obico.py" "$@"
