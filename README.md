# Abdullah iTech Remote

A Windows remote-desktop client (single portable `.exe`) for Abdullah iTech's
own client-support work: your own ID/password on the left, partner
ID/password on the right — install it only on clients' PCs, connect, and work.

## Based on RustDesk (open source)

This project is a rebranded build of the open-source
[RustDesk](https://github.com/rustdesk/rustdesk) client. No RustDesk source
code is copied into this repository: the GitHub Actions workflow checks out
the official RustDesk source at a pinned release tag, applies the branding
patches in `scripts/apply-branding.py` (name, logo, icon, server settings),
and builds the Windows executable on a GitHub-hosted Windows runner.

- Upstream: https://github.com/rustdesk/rustdesk
- Pinned upstream version: see `rustdesk_ref` input in
  `.github/workflows/build-windows.yml` (default `1.5.5`)
- Toolchain (from upstream CI): Rust 1.75, Flutter 3.24.5, windows-2022 runner

## Licence — AGPL-3.0

RustDesk is licensed under the GNU Affero General Public License v3.0.
Abdullah iTech Remote is a modified version, so it is distributed under the
same licence:

- The full licence text ships with every build (`LICENCE` in the artifact).
- Corresponding source: this repository (branding patches + workflow) plus
  the official RustDesk source at the pinned tag named in `SOURCE.txt`
  inside every build artifact. Anyone who receives the executable can get
  the complete source from those two places and rebuild it.
- "Abdullah iTech" name and logo are branding only; they do not change the
  licence of the underlying code.

## Server settings (switchable)

Edit `config/server.json`:

```json
{
  "server_host": "",
  "server_key": "",
  "api_server": ""
}
```

- Empty values (default) = RustDesk's free public server. **Testing only** —
  RustDesk states it is for demonstration, the controlling PC must sign in
  with Google/GitHub, and it may change or stop at any time. Do not use it
  for real client work.
- `api_server` is currently **not applied** by the build (placeholder only).
  `server_host` and `server_key` must be set together or both left empty;
  the build fails otherwise.
- For client work, run your own small RustDesk server (`hbbs` + `hbbr`,
  ports 21115–21117 TCP and 21116 UDP), then put its host name in
  `server_host` and its public key in `server_key`, commit, and rebuild.
  Nothing else changes.

Never commit a permanent password or any secret to this repository.

## Build

GitHub → Actions → "Build Abdullah iTech Remote (Windows)" → Run workflow.
When it finishes (roughly 30–60 minutes), download the
`Abdullah-iTech-Remote-Windows-x64` artifact: it contains
`Abdullah-iTech-Remote.exe` (portable, unsigned — Windows SmartScreen will
warn on first run), `LICENCE`, and `SOURCE.txt`.

## Status

Preparation build for testing on the owner's own PCs first. Not for public
distribution.
