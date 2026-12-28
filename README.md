# gnome-night-shift

Switch GNOME between light and dark at sunrise and sunset:
systemd timers (`gnome-night-shift`) for the Night Shift extension

---

The helper for the [Night Shift GNOME extension](https://github.com/christophermca/gnome-shell-extension-night-shift):
it switches GNOME between light and dark at sunrise and sunset.

It uses [`nocturne-shift`](https://pypi.org/project/nocturne-shift/) to get the
sunrise and sunset times, and installs systemd timers that run
`gnome-night-shift fetch` daily and `gnome-night-shift check` every minute.

## Install

Install the Night Shift extension first, then:

```sh
pipx install gnome-night-shift
gnome-night-shift services setup
```

Requires Linux with systemd, and the `systemctl` and `gsettings` commands, which
every GNOME desktop has.

Without a `SCHEMA_PATH`, `services setup` uses the schemas GNOME Shell installed
with the extension, in
`~/.local/share/gnome-shell/extensions/night-shift@christophermca.github.io/schemas`,
and stops with a message if they aren't there yet. If the extension is installed
system-wide (for example under `/usr/share/gnome-shell/extensions/`), pass its
`schemas` folder:

```sh
gnome-night-shift services setup /usr/share/gnome-shell/extensions/night-shift@christophermca.github.io/schemas
```

### Upgrading

```sh
pipx upgrade gnome-night-shift
```

Upgrading from 1.x updates the timers to the new commands automatically.

## Usage

```sh
# Timers
gnome-night-shift services setup [SCHEMA_PATH]   # write, link and start the timers
gnome-night-shift services stop
gnome-night-shift services start
gnome-night-shift services run-once              # run the fetch and the day/night check now
gnome-night-shift services teardown              # stop and remove the timers

# What the timers run
gnome-night-shift fetch     # get today's sunrise and sunset times (was nocturne-shift -w)
gnome-night-shift check     # switch light or dark for the current time (was nocturne-shift -c)
```

## Location

With **automatic location detection** turned on in the extension's preferences,
`fetch` asks [Geoclue](https://gitlab.freedesktop.org/geoclue/geoclue) for your
location over D-Bus. Location services must be on in
GNOME Settings → Privacy → Location.

With it turned off, or if Geoclue can't find you, set a static latitude and
longitude in the extension's preferences.

## Troubleshooting

- **Times never load:** run `gnome-night-shift services run-once`, then check
  `journalctl --user -u get-sunrise-sunset.service -n 20`
- **Timers aren't running:** `systemctl --user list-timers | grep -i sun`

## Uninstall

```sh
gnome-night-shift services teardown
pipx uninstall gnome-night-shift
```

[![PyPI](https://img.shields.io/pypi/v/gnome-night-shift)](https://pypi.org/project/gnome-night-shift/)

[![Publish to PyPI](https://github.com/christophermca/gnome-night-shift/actions/workflows/test.yml/badge.svg)](https://github.com/christophermca/gnome-night-shift/actions/workflows/test.yml)

[![AI-assisted code](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/christophermca/gnome-night-shift/badges/ai-assisted.json)](https://github.com/christophermca/gnome-night-shift/actions/workflows/ai-assisted-badge.yml)
