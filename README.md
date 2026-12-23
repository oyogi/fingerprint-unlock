<div align="center">

# Screen-Off Fingerprint

**Unlock GNOME with your finger, even with the screen off.**

![GNOME 51](https://img.shields.io/badge/GNOME-51-4a86cf?logo=gnome&logoColor=white)
[![Release](https://img.shields.io/github/v/release/oyogi/screen-off-fingerprint?color=1a5fb4)](https://github.com/oyogi/screen-off-fingerprint/releases/latest)
[![CI](https://github.com/oyogi/screen-off-fingerprint/actions/workflows/ci.yml/badge.svg)](https://github.com/oyogi/screen-off-fingerprint/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-1a5fb4)](LICENSE)

[Português](README.pt-BR.md)

</div>

When the screen is locked, GNOME, the desktop of Ubuntu and Fedora Workstation, only turns
the fingerprint reader on after you press a key or click. This small program turns it on
right away, so you just touch the reader, even if the screen is off.

It is not an extension, and it does not need the administrator password.

## Before you install

Add your finger in **Settings → System → Users → Fingerprint Authentication**, if you have
not yet.

If that option does not show up, Linux does not
[support your reader](https://fprint.freedesktop.org/supported-devices.html) yet. For the
Samsung Galaxy Book2 360 and Book3 360,
[this driver](https://github.com/oyogi/galaxy-book-fingerprint-fedora) solves that on
Fedora.

## Install

Open the **Terminal** app, paste this and press Enter:

```sh
curl -fsSL https://github.com/oyogi/screen-off-fingerprint/releases/latest/download/install.sh | bash
```

## Use

Lock the screen, with <kbd>Windows</kbd>+<kbd>L</kbd> for example, and touch the reader
when you want to come back.

- If the reader is in the power button, touch it **without pressing**.
- A wrong finger turns the screen on and shows a message. After 5 of them, press a key and
  unlock the usual way.
- If the laptop went to sleep, wake it up first. If your finger is already on the reader,
  lift it and touch again.
- Your password still works. The first login after you turn the laptop on does not change.

## Update

Run the install command again.

## Remove

```sh
curl -fsSL https://github.com/oyogi/screen-off-fingerprint/releases/latest/download/install.sh | bash -s remove
```

If the service cannot be stopped or disabled, the installer keeps the files.
Check `systemctl --user status screen-off-fingerprint` and retry the removal.

## Good to know

- It is made for convenience. Many readers see only a small part of your finger, and a fake
  one can fool them.
- GNOME's password screen no longer says that you can use your finger, but it works there
  too.
- The reader stays on while the screen is locked. On the laptop where it was tested, that
  takes less than 1% of one processor core.
- It was tested with GNOME 51 and Fedora 45 on a Samsung Galaxy Book3 360 (NP730QFG).
  Sleep, the power button and reader failures were tested in a virtual machine with a
  simulated reader. On Ubuntu and Arch Linux, only the automated tests ran. Do you have
  another laptop?
  [Tell me how it went](https://github.com/oyogi/screen-off-fingerprint/issues/new?template=laptop.yml).

## How it works

[`screen-off-fingerprint`](screen-off-fingerprint) is a short Python script that starts
with your desktop. When the screen locks, it asks fprintd, the fingerprint service of
Linux, to wait for a finger. When fprintd recognizes it, the script asks systemd to unlock
your session, like `loginctl unlock-session` does. It never sees your fingerprint.
[More about security](SECURITY.md).

People have asked GNOME to
[do this by itself](https://gitlab.gnome.org/GNOME/gnome-shell/-/issues/4777) since 2021.
Once it does, you will not need this project anymore.

[Contributing](CONTRIBUTING.md) · [Accessibility](ACCESSIBILITY.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)

Not affiliated with the GNOME Project.
