# gnome-night-shift

Switch GNOME between light and dark at sunrise and sunset:
systemd timers (`gnome-night-shift`) for the Night Shift extension

---

The helper for the [Night Shift GNOME extension](https://github.com/christophermca/gnome-shell-extension-night-shift):
it switches GNOME between light and dark at sunrise and sunset.

It uses [`nocturne-shift`](https://pypi.org/project/nocturne-shift/) to get the
sunrise and sunset times, and installs systemd timers that run
`gnome-night-shift fetch` daily and `gnome-night-shift check` every minute,
managed with the `gnome-night-shift services` command:

```sh
# Services-cli
gnome-night-shift services setup [SCHEMA_PATH]   # write, link and start the timers
gnome-night-shift services stop
gnome-night-shift services start
gnome-night-shift services run-once              # run the fetch and the day/night check now
gnome-night-shift services teardown              # stop and remove the timers

# core function
gnome-night-shift fetch     # Takes place of nocturne-shift -w
gnome-night-shift check     # Takes place of nocturne-shift -c
```

It talks to your user systemd over the session bus (the D-Bus API that
`systemctl --user` uses), so it doesn't need `systemctl` itself.

Install the Night Shift extension first, then run `gnome-night-shift services setup`
once. Without a `SCHEMA_PATH` it uses the schemas GNOME Shell installed with
the extension, in
`~/.local/share/gnome-shell/extensions/night-shift@christophermca.github.io/schemas`,
and stops with a message if they aren't there yet.

If the extension is installed system-wide (for example under
`/usr/share/gnome-shell/extensions/`), pass its `schemas` folder as
`SCHEMA_PATH`.

## Install

```sh
pipx install --system-site-packages gnome-night-shift
```

`--system-site-packages` uses your distro's PyGObject instead of building it.
Requires Linux with systemd. If pipx tries to build PyGObject anyway (its uv
backend ignores system packages), add `--backend pip`.

[![PyPI](https://img.shields.io/pypi/v/gnome-night-shift)](https://pypi.org/project/gnome-night-shift/)

[![Publish to PyPI](https://github.com/christophermca/gnome-night-shift/actions/workflows/test.yml/badge.svg)](https://github.com/christophermca/gnome-night-shift/actions/workflows/test.yml)

[![AI-assisted code](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/christophermca/gnome-night-shift/badges/ai-assisted.json)](https://github.com/christophermca/gnome-night-shift/actions/workflows/ai-assisted-badge.yml)
