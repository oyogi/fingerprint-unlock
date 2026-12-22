# Security

Please do not describe a vulnerability in a public issue. Use **Report a vulnerability** in
the [Security tab](https://github.com/oyogi/screen-off-fingerprint/security). If the button
is missing, open an issue that only asks for a private contact. Fixes go into the latest
version.

## What to expect

- The program runs as your user, without administrator rights, and does not use the
  network.
- It asks systemd to unlock your own session. Any program that runs as your user can do
  that already.
- It never sees your fingerprint. fprintd compares it and only tells the result.
- After 5 wrong fingers, it stops until the next unlock. GNOME's own prompt keeps its own
  limit.
- Going to sleep wins over unlocking. If the reader is in the power button, pressing it
  does not leave the laptop unlocked.

## Known limits

- Many readers see only a small part of the finger, and a fake one can fool them. For
  anything that needs more than convenience, use a strong password and not this program.
- The unlock skips whatever else you set up for the lock screen, such as a security key.
