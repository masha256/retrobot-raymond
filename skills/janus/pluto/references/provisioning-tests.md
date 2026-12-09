# Running Pluto's provisioning test suite on uranus

- `shellcheck` is not a system package here. A static v0.10.0 binary lives at `~/.local/bin/shellcheck`
  (from the GitHub release tarball). Run the suite as
  `SHELLCHECK=$HOME/.local/bin/shellcheck bash scripts/provision/test/run.sh`. Without it the
  "shellcheck available" check fails and the shell lint gates don't run.
- Under shellcheck 0.10 the suite has one pre-existing failure on main: `shellcheck -x files/pluto-backup`
  SC2317 (info, "command appears to be unreachable" in a trap/cleanup function). Expect
  `385 passed, 1 failed` with exactly that failure. Tell implementers and reviewers up front so they
  don't chase it as their own breakage; any other failure is real.
