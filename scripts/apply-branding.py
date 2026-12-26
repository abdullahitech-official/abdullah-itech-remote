#!/usr/bin/env python3
"""Apply Abdullah iTech Remote branding to a checkout of official RustDesk.

Usage:
    python3 apply-branding.py <rustdesk-src-dir> <builder-repo-dir> \
        [--server-host HOST] [--server-key KEY]

Server settings come from <builder-repo-dir>/config/server.json; the CLI
flags (from workflow inputs) override them when non-empty. Empty host/key
keeps upstream defaults = RustDesk free public server (testing only).

Every patch is verified: if an expected upstream string is not found exactly
once, the script fails loudly instead of silently shipping an unbranded or
half-branded build. That is intentional - when upstream changes, fix the
patch here, do not ignore it.
"""
import argparse
import json
import pathlib
import shutil
import sys

# Internal app name must stay a single token: upstream uses APP_NAME as the
# Windows service name (unquoted in `sc create ...`), install folder and
# config folder, so spaces would break install/service. The visible product
# name "Abdullah iTech Remote" is set in Runner.rc and shown via the logo.
APP_NAME_INTERNAL = "AbdullahITechRemote"
PRODUCT_NAME = "Abdullah iTech Remote"
COMPANY_NAME = "Abdullah iTech"


def patch(path: pathlib.Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        sys.exit(f"PATCH FAILED [{label}]: expected exactly 1 occurrence of "
                 f"{old!r} in {path}, found {count}. Upstream changed - "
                 f"update scripts/apply-branding.py.")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"patched [{label}] {path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="RustDesk source checkout directory")
    ap.add_argument("builder", help="This builder repository directory")
    ap.add_argument("--server-host", default="")
    ap.add_argument("--server-key", default="")
    args = ap.parse_args()

    src = pathlib.Path(args.src)
    builder = pathlib.Path(args.builder)

    cfg = json.loads((builder / "config" / "server.json").read_text(encoding="utf-8"))
    server_host = (args.server_host or cfg.get("server_host", "") or "").strip()
    server_key = (args.server_key or cfg.get("server_key", "") or "").strip()
    if cfg.get("api_server"):
        print("WARNING: config/server.json api_server is set but NOT applied "
              "(not implemented) - it has no effect on the build.")
    if bool(server_host) != bool(server_key):
        sys.exit("CONFIG ERROR: server_host and server_key must be set "
                 "together (own server) or both empty (public test server). "
                 "One without the other builds fine but cannot connect.")
    for label, value in (("server_host", server_host), ("server_key", server_key)):
        if any(c in value for c in '"\\') or any(c.isspace() for c in value):
            sys.exit(f"CONFIG ERROR: {label} contains a quote, backslash or "
                     f"whitespace: {value!r}")

    # Fail before patching anything if a branding asset is missing, so a
    # fixed re-run does not die on already-patched text.
    for asset in ("app_icon.ico", "icon.png"):
        if not (builder / "branding" / asset).is_file():
            sys.exit(f"Missing branding asset: {builder / 'branding' / asset}")

    # --- App name (internal, single token) ---------------------------------
    patch(src / "libs/hbb_common/src/config.rs",
          'pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());',
          f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{APP_NAME_INTERNAL}".to_owned());',
          "app-name")

    # --- Server (only when own server is configured) ------------------------
    if server_host:
        patch(src / "libs/hbb_common/src/config.rs",
              'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
              f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{server_host}"];',
              "rendezvous-server")
        print(f"server: own server {server_host}")
    else:
        print("server: upstream free public server (TESTING ONLY)")
    if server_key:
        # Replace whatever upstream public key is pinned, by pattern.
        import re
        p = src / "libs/hbb_common/src/config.rs"
        text = p.read_text(encoding="utf-8")
        new_text, n = re.subn(r'pub const RS_PUB_KEY: &str = "[^"]*";',
                              f'pub const RS_PUB_KEY: &str = "{server_key}";',
                              text)
        if n != 1:
            sys.exit(f"PATCH FAILED [server-key]: RS_PUB_KEY pattern found {n} times")
        p.write_text(new_text, encoding="utf-8")
        print("patched [server-key]")

    # --- Windows runner: product name / description / company ---------------
    rc = src / "flutter/windows/runner/Runner.rc"
    patch(rc, 'VALUE "FileDescription", "RustDesk Remote Desktop"',
          f'VALUE "FileDescription", "{PRODUCT_NAME} - Secure Remote Desktop & Access"',
          "rc-description")
    patch(rc, 'VALUE "ProductName", "RustDesk"',
          f'VALUE "ProductName", "{PRODUCT_NAME}"', "rc-product")
    # CompanyName line exists in some versions; patch if present, else skip.
    if '"CompanyName"' in rc.read_text(encoding="utf-8"):
        import re
        text = rc.read_text(encoding="utf-8")
        text, n = re.subn(r'VALUE "CompanyName", "[^"]*"',
                          f'VALUE "CompanyName", "{COMPANY_NAME}"', text)
        if n != 1:
            sys.exit(f"PATCH FAILED [rc-company]: expected exactly 1 "
                     f"CompanyName value in {rc}, found {n}.")
        rc.write_text(text, encoding="utf-8")
        print("patched [rc-company]")

    # --- Logo / icon assets ---------------------------------------------------
    branding = builder / "branding"
    copies = [
        (branding / "app_icon.ico", src / "flutter/windows/runner/resources/app_icon.ico"),
        (branding / "app_icon.ico", src / "res/icon.ico"),
        (branding / "icon.png", src / "res/icon.png"),
        # tray icon: src/tray.rs load_icon_from_asset() reads this path
        (branding / "icon.png", src / "flutter/assets/icon.png"),
        # NOTE: flutter/assets/logo*.png have no consumer at upstream 1.5.5
        # (in-app mark is flutter/assets/icon.svg, not patched) - do not
        # copy dead files into the bundle.
    ]
    for from_path, to_path in copies:
        if not from_path.is_file():
            sys.exit(f"Missing branding asset: {from_path}")
        to_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(from_path, to_path)
        print(f"copied {from_path.name} -> {to_path.relative_to(src)}")

    print("Branding applied OK.")


if __name__ == "__main__":
    main()
