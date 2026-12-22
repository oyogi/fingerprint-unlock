# Contributing

The most useful thing you can do is
[tell how it went on your laptop](https://github.com/oyogi/screen-off-fingerprint/issues/new?template=laptop.yml).
Bug reports and pull requests are welcome too. For a larger change, open an issue first.

## Try a change

```sh
git clone https://github.com/oyogi/screen-off-fingerprint.git
cd screen-off-fingerprint
./install.sh
journalctl --user -f -u screen-off-fingerprint
```

Inside the repository, `install.sh` uses your files instead of downloading the release. The
last command shows what the program does while you lock and unlock the screen.

## Files

| File | What it does |
| --- | --- |
| `screen-off-fingerprint` | waits for a finger while the session is locked, and unlocks it |
| `screen-off-fingerprint.service` | starts the program with the desktop |
| `install.sh` | installs, updates and removes both |
| `tests/unlock.py` | runs the program against fake system services |
| `tests/install.sh` | runs the installer in a throwaway home folder |

## Before a pull request

- Run `shellcheck install.sh tests/install.sh`, `tests/unlock.py` and `tests/install.sh`.
  They touch neither your session nor your reader. On Fedora, they need
  `sudo dnf install ShellCheck dbus-daemon python3-gobject-base`.
- If you have a reader, unlock with the screen off, and do it again after the laptop sleeps.
  If the reader is in the power button, press it to sleep: the laptop has to wake up locked.
- Keep `README.md` and `README.pt-BR.md` the same.
- Use [Conventional Commits](https://www.conventionalcommits.org), such as `fix(install): …`.

## Release

Add the version to `CHANGELOG.md`, commit it as `chore(release): 1.0.0` and push the tag
`v1.0.0`. GitHub tests and publishes the files.
