#!/bin/sh
# Runs the checks of an outside change on macOS without network and without your files.
# Read the change first. usage: sh ci/outside.sh PULL_REQUEST_NUMBER   (or a folder with a clone)
set -e
command -v sandbox-exec >/dev/null || { echo "needs sandbox-exec (macOS). Elsewhere use a container or a virtual machine without network." >&2; exit 2; }
WORK=$(cd "$(mktemp -d)" && pwd -P); FIRST=$(cd "$(mktemp -d)" && pwd -P); SECOND=$(cd "$(mktemp -d)" && pwd -P); trap 'rm -rf "$WORK" "$FIRST" "$SECOND"' EXIT
REPO=$(cd "$(dirname "$0")/.." && pwd -P)
if [ -d "$1" ]; then git clone -q --no-hardlinks "$1" "$WORK/change"
else
  git clone -q "$REPO" "$WORK/change"
  git -C "$REPO" fetch -q origin "pull/$1/head"
  git -C "$WORK/change" fetch -q "$REPO" "$(git -C "$REPO" rev-parse FETCH_HEAD)"
  git -C "$WORK/change" checkout -q FETCH_HEAD
fi
# The git behind the wrapper of macOS, which wants a cache outside.
TOOLS=$(dirname "$(xcrun --find git 2>/dev/null || command -v git)")
# A file or folder of the change with the name of a part of Python would be taken for it.
python3 -I -c 'import os, sys
if sys.version_info < (3, 10): sys.exit("needs Python 3.10 or newer as python3")
odd = [name for name in os.listdir(sys.argv[1]) if name.split(".")[0] in sys.stdlib_module_names or name.endswith(".py") and name != "run.py" or name in ("ci", "tests") and os.path.islink(os.path.join(sys.argv[1], name))]
sys.exit("refused, read these first: " + ", ".join(odd) if odd else 0)' "$WORK/change"
prepare() {  # a fresh place of its own for each run; what one run leaves the other never sees
  mkdir "$1/home" "$1/tmp"
  cp -R "$WORK/change" "$1/change"
  rm -rf "$1/change/ci"; cp -R "$REPO/ci" "$1/change/ci"  # what the change does to the checks has to be read, not run
  cat > "$WORK/profile" <<P
(version 1)
(allow default)
(deny network*)
(deny mach-lookup)
(deny appleevent-send)
(deny signal (target others))
(deny file-write*)
(deny file-read* (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/folders"))
(allow file-read* file-write* (subpath "$1"))
(allow file-read-metadata)
(allow file-write* (literal "/dev/null") (literal "/dev/tty"))
P
}
run() {
  place=$1; shift
  (cd "$place/change" && env -i PATH="$TOOLS:$PATH" HOME="$place/home" TMPDIR="$place/tmp" LANG=en_US.UTF-8 sandbox-exec -f "$WORK/profile" python3 -B "$@")
}
prepare "$FIRST"
run "$FIRST" ci/check.py
run "$FIRST" -m unittest discover -s tests
# Once more with our own tests. One that fails here was changed by the change: read why.
prepare "$SECOND"
rm -rf "$SECOND/change/tests"; cp -R "$REPO/tests" "$SECOND/change/tests"
echo "Now with the tests from here:"
run "$SECOND" -m unittest discover -s tests
echo "Green is no proof: the change runs inside these tests. Read it."
