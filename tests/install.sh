#!/bin/bash
# usage: tests/install.sh, in a throwaway home with a fake systemctl, reader and download
set -euo pipefail

repo=$(realpath "$(dirname "$0")/..")
HOME=$(mktemp -d)
trap 'rm -rf "$HOME"' EXIT
export HOME LC_ALL=C PATH=$HOME/bin:$PATH FINGERS=" - #0: right-index-finger"
unset SUDO_USER
cd "$HOME"

program=.local/libexec/screen-off-fingerprint
unit=.config/systemd/user/screen-off-fingerprint.service

mkdir bin
cat >bin/systemctl <<'FAKE'
#!/bin/bash
echo "$*" >>"$HOME/systemctl.log"
if [[ $* == *"disable --now"* && -e $HOME/refuse-stop ]]; then exit 1; fi
if [[ $* == *"is-active"* ]]; then
    echo "${STATE-inactive}"
    [[ ${STATE-} == active ]] && exit 0
    exit 3
fi
exit 0
FAKE
cat >bin/fprintd-list <<'FAKE'
#!/bin/bash
echo "$FINGERS"
[[ $FINGERS != "No devices available" ]]
FAKE
cat >bin/curl <<FAKE
#!/bin/bash
cp "$repo/\${4##*/}" "\$3"
FAKE
chmod +x bin/*

expect() {
    if ! "${@:2}"; then
        echo "FAIL: $1" >&2
        exit 1
    fi
    echo "ok: $1"
}
refuses() { ! "$repo/install.sh" >output 2>&1; }
refuses_removal() { ! "$repo/install.sh" remove >output 2>&1; }
says() { grep -q "$1" output; }
called() { grep -qx -- "--user $1 screen-off-fingerprint" systemctl.log; }
installed() { [[ -x $program && $(<"$program") == "$(<"$repo/screen-off-fingerprint")" && $(<"$unit") == "$(<"$repo/screen-off-fingerprint.service")" ]]; }
clean() { [[ ! -e $program && ! -e $unit ]]; }

SUDO_USER=someone expect "refuses sudo" refuses
expect "and says why" says "without sudo"
FINGERS="No devices available" expect "refuses a computer without a reader" refuses
expect "and says why" says "No devices available"
head -n -1 "$repo/install.sh" | bash
expect "a download cut short does nothing" clean

"$repo/install.sh" >output
expect "installs from the repository" installed
expect "starts with the desktop" called "--quiet enable"
expect "starts right away" called restart
expect "tells what to do" says "touch the reader"

touch refuse-stop
expect "refuses removal if disable fails" refuses_removal
expect "explains a failed stop" says "Could not stop"
expect "keeps the files for a retry" installed
rm refuse-stop
"$repo/install.sh" remove >/dev/null
expect "removes everything" clean
expect "stops it" called "--quiet disable --now"
touch refuse-stop
"$repo/install.sh" remove >/dev/null
expect "repeated removal is harmless" clean
touch "$program"
STATE=active expect "a running service still needs to stop" refuses_removal
STATE='' expect "no answer from systemd is not a stop" refuses_removal
expect "leaves the program for a retry" test -f "$program"
"$repo/install.sh" remove >/dev/null
expect "cleans up a leftover program once stopped" clean
rm refuse-stop

# keep in step with the readme
FINGERS="User someone has no fingers enrolled for a reader." bash <"$repo/install.sh" >output
expect "installs from a download" installed
expect "tells to add a finger" says "add your finger"
bash -s remove <"$repo/install.sh" >/dev/null
expect "removes from a download" clean
