# AGENTS.md

Unlocks GNOME with the fingerprint reader while the screen is off: a Python script that
runs as a systemd user service, and its installer. The files and how to try a change are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## Commands

| Command | What it checks |
| --- | --- |
| `shellcheck install.sh tests/install.sh` | the scripts |
| `tests/unlock.py` | the program, against fake system services on a private bus, about 10 seconds |
| `tests/unlock.py a_forged_match_does_not_count` | one case |
| `tests/install.sh` | the installer, in a throwaway home folder |

## Rules

- Never run `install.sh`, lock the screen or unlock the session on the computer in use
  without asking. The tests do not touch it.
- When in doubt, the session stays locked. Only a `verify-match` for the reading that the
  program itself started may unlock it.
- Going to sleep wins over unlocking. Pressing a power button with a reader in it also
  reads the finger, so keep the pause before `Unlock` and the check after it.
- A change in behavior comes with a case in `tests/unlock.py` that fails without it.
- No GNOME Shell extension, no administrator rights, no network and nothing to install
  besides fprintd and PyGObject.
- `install.sh` runs through `curl … | bash`, so everything stays inside functions and a
  download cut short runs nothing.
- Every message of the installer has an English and a Portuguese text, through `say` or
  `fail`.
- `README.md` and `README.pt-BR.md` say the same.
- Comments are few and in lowercase. They give reasons, they do not retell the code.
- Say so when a change was not tried on a laptop with a reader.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org). A `v*` tag
  publishes a release, so leave tags to the author.
