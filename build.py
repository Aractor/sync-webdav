#!/usr/bin/env python3
"""Build the standalone Unraid installer for Sync.com WebDAV.

Run `python3 build.py` to regenerate `sync-webdav-unraid.plg` beside this file.
The builder embeds the service script and Settings page from `src/`, adds the
array event hooks and install/remove scripts, and writes the resulting XML.
Unraid runs the embedded scripts during installation, removal, and array events.
"""

from hashlib import sha256
from pathlib import Path
from xml.sax.saxutils import escape

# Locate the project files and define their destinations on Unraid.
ROOT = Path(__file__).resolve().parent
PLUGIN = "/usr/local/emhttp/plugins/sync-webdav-unraid"
COMMAND = f"{PLUGIN}/scripts/sync-webdav-unraid"
LINK = "/usr/local/sbin/sync-webdav-unraid"


def inline(script):
    # Escape shell and page text so it can be embedded in XML.
    return f"<INLINE>{escape(script)}</INLINE>"


def installed_file(path, mode, content):
    # Match Unraid's inline file formatting before calculating the checksum.
    content = content.strip() + "\n"
    digest = sha256(content.encode("utf-8")).hexdigest()
    return (
        f'<FILE Name="{path}" Mode="{mode}">\n'
        f'<SHA256>{digest}</SHA256>\n{inline(content)}\n</FILE>\n'
    )


def lifecycle_script(content, method="install"):
    # Tell Unraid when to execute the embedded Bash script.
    return f'<FILE Run="/bin/bash" Method="{method}">\n{inline(content)}</FILE>\n'


# Start the manifest with the plugin version, requirements, and changelog.
manifest = """<?xml version="1.0" encoding="UTF-8"?>
<PLUGIN name="sync-webdav-unraid" version="2026.11.29a" min="7.0.0" launch="Settings/SyncWebDAV">
<CHANGES>
###2026.11.29a
- Fix startup readiness detection with Sync WebDAV v1.2.2.
###2026.11.29
- Initial Sync.com WebDAV integration.
</CHANGES>
"""

# Embed the service command and its Unraid Settings page.
manifest += installed_file(COMMAND, "0755", (ROOT / "src/sync-webdav-unraid").read_text())
manifest += installed_file(
    f"{PLUGIN}/SyncWebDAV.page", "0644", (ROOT / "src/SyncWebDAV.page").read_text()
)

# Add the hooks that handle array startup and shutdown.
manifest += installed_file(
    f"{PLUGIN}/event/started", "0755", f"#!/bin/bash\nexec {COMMAND} array-start\n"
)
manifest += installed_file(
    f"{PLUGIN}/event/stopping_svcs", "0755", f"#!/bin/bash\nexec {COMMAND} stop\n"
)

# Add the install script that links the command and sets up the vendor server.
manifest += lifecycle_script(f"""
set -e
ln -sfn {COMMAND} {LINK}
if mountpoint -q /mnt/user && [[ -d /mnt/user/appdata ]]; then
    {COMMAND} install || echo "Vendor download can be retried with sync-webdav-unraid login."
    {COMMAND} array-start || echo "See sync-webdav-unraid logs for service startup details."
fi
echo "Start the array and run sync-webdav-unraid login to finish setup."
""")

# Add the removal script that stops WebDAV and removes the plugin files.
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

# Close the manifest and write the installable plugin.
(ROOT / "sync-webdav-unraid.plg").write_text(manifest + "</PLUGIN>\n")
