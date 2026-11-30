#!/usr/bin/env python3
"""Build the standalone Unraid PLG from the source files."""

from hashlib import sha256
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
PLUGIN = "/usr/local/emhttp/plugins/sync-webdav-unraid"
COMMAND = f"{PLUGIN}/scripts/sync-webdav-unraid"
LINK = "/usr/local/sbin/sync-webdav-unraid"


def inline(script):
    return f"<INLINE>{escape(script)}</INLINE>"


def installed_file(path, mode, content):
    content = content.strip() + "\n"
    digest = sha256(content.encode("utf-8")).hexdigest()
    return (
        f'<FILE Name="{path}" Mode="{mode}">\n'
        f'<SHA256>{digest}</SHA256>\n{inline(content)}\n</FILE>\n'
    )


def lifecycle_script(content, method="install"):
    return f'<FILE Run="/bin/bash" Method="{method}">\n{inline(content)}</FILE>\n'


manifest = """<?xml version="1.0" encoding="UTF-8"?>
<PLUGIN name="sync-webdav-unraid" version="2026.11.29a" min="7.0.0" launch="Settings/SyncWebDAV">
<CHANGES>
###2026.11.29a
- Fix startup readiness detection with Sync WebDAV v1.2.2.
###2026.11.29
- Initial Sync.com WebDAV integration.
</CHANGES>
"""

manifest += installed_file(COMMAND, "0755", (ROOT / "src/sync-webdav-unraid").read_text())
manifest += installed_file(
    f"{PLUGIN}/SyncWebDAV.page", "0644", (ROOT / "src/SyncWebDAV.page").read_text()
)
manifest += installed_file(
    f"{PLUGIN}/event/started", "0755", f"#!/bin/bash\nexec {COMMAND} array-start\n"
)
manifest += installed_file(
    f"{PLUGIN}/event/stopping_svcs", "0755", f"#!/bin/bash\nexec {COMMAND} stop\n"
)
manifest += lifecycle_script(f"""
set -e
ln -sfn {COMMAND} {LINK}
if mountpoint -q /mnt/user && [[ -d /mnt/user/appdata ]]; then
    {COMMAND} install || echo "Vendor download can be retried with sync-webdav-unraid login."
    {COMMAND} array-start || echo "See sync-webdav-unraid logs for service startup details."
fi
echo "Start the array and run sync-webdav-unraid login to finish setup."
""")
manifest += lifecycle_script(
    f"""
set -e
if [[ -x {COMMAND} ]]; then
    {COMMAND} disable
fi
rm -f -- {LINK}
rm -rf -- {PLUGIN}
""",
    method="remove",
)

(ROOT / "sync-webdav-unraid.plg").write_text(manifest + "</PLUGIN>\n")
