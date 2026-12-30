#!/bin/sh
# Runs the checks of an outside change on macOS without network and without your files.
# Read the change first. usage: sh ci/outside.sh PULL_REQUEST_NUMBER   (or a folder with a clone)
set -e
command -v sandbox-exec >/dev/null || { echo "needs sandbox-exec (macOS). Elsewhere use a container or a virtual machine without network." >&2; exit 2; }
WORK=$(cd "$(mktemp -d)" && pwd -P); trap 'rm -rf "$WORK"' EXIT
REPO=$(cd "$(dirname "$0")/.." && pwd -P)
if [ -d "$1" ]; then git clone -q --no-hardlinks "$1" "$WORK/change"
else
  git clone -q "$REPO" "$WORK/change"
  git -C "$REPO" fetch -q origin "pull/$1/head"
  git -C "$WORK/change" fetch -q "$REPO" "$(git -C "$REPO" rev-parse FETCH_HEAD)"
  git -C "$WORK/change" checkout -q FETCH_HEAD
fi
mkdir "$WORK/home" "$WORK/tmp" "$WORK/ours"
cat > "$WORK/ours/profile" <<P
(version 1)
(allow default)
(deny network*)
(deny mach-lookup)
(deny appleevent-send)
(deny signal (target others))
(deny file-write*)
(deny file-read* (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/folders"))
(allow file-read* file-write* (subpath "$WORK"))
(deny file-write* (subpath "$WORK/ours"))
(allow file-read-metadata)
(allow file-write* (literal "/dev/null") (literal "/dev/tty"))
P
# The git behind the wrapper of macOS, which wants a cache outside.
TOOLS=$(dirname "$(xcrun --find git 2>/dev/null || command -v git)")
# A file of the change with the name of a part of Python would be taken for it.
cd "$WORK/change"
for one in *.py; do test "$one" = run.py || { echo "the change has $one beside run.py: refused, read it" >&2; exit 2; }; done
test ! -L ci && test ! -L tests || { echo "the change makes ci or tests a link: refused" >&2; exit 2; }
cp -R "$WORK/change" "$WORK/again"
# The checks themselves come from here. What the change does to them has to be read, not run.
run() {
  env -i PATH="$TOOLS:$PATH" HOME="$WORK/home" TMPDIR="$WORK/tmp" LANG=en_US.UTF-8 sandbox-exec -f "$WORK/ours/profile" python3 -B "$@"
}
rm -rf ci; cp -R "$REPO/ci" ci
run ci/check.py
run -m unittest discover -s tests
# Once more in a fresh copy with our own tests. One that fails here was changed by the change: read why.
cd "$WORK/again"
rm -rf ci tests; cp -R "$REPO/ci" ci; cp -R "$REPO/tests" tests
echo "Now with the tests from here:"
run -m unittest discover -s tests
echo "Green is no proof: the change runs inside these tests. Read it."
