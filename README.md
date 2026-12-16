# Sync.com WebDAV for Unraid

This plugin installs Sync.com’s official Linux WebDAV server and runs it as `syncwebdav` with a private primary group and no supplementary groups. It targets Unraid 7 and can run before the array starts when pre-array mode is enabled.

## Install and sign in

Copy [`sync-webdav-unraid.plg`](sync-webdav-unraid.plg) to your server, keeping the filename. From the Unraid root terminal, run the following with the actual path to the file.

```sh
plugin install /path/to/sync-webdav-unraid.plg
sync-webdav-unraid login
```

For default array-backed storage, start the array before signing in. To set up pre-array access, first open **Settings → Sync.com WebDAV**, check **Make available before array is started**, and click **Save Changes**. After sign-in, click **Start WebDAV**. To start automatically next time, check **Enable WebDAV Autostart** and save.

During login, open the Sync.com URL in your browser and paste the authorization code into the Unraid terminal. Save the generated WebDAV password when it appears. Plugin installation detects the server CPU and downloads the matching Sync WebDAV 1.2.3 Linux executable (x86-64 or ARM64). It checks the binary against the SHA-256 pinned in the plugin, then installs it before sign-in. The verified download is cached on the boot drive for use after reboot.

Connect a WebDAV client running on Unraid to `http://127.0.0.1:4918/` with username `sync` and the generated password. To verify authenticated access, run the following from the server. Curl prompts for the password. A successful folder listing returns HTTP 207.

```sh
curl --noproxy '*' --user sync -X PROPFIND -H 'Depth: 1' -i http://127.0.0.1:4918/
```

## Settings

The page displays the service status, active WebDAV version when running, and current storage mode.

| Setting | Behavior |
|---|---|
| **Enable auto updates** | Enables Sync.com's updater for the service account. Updated executables persist with its profile. With the setting off, WebDAV uses the plugin's verified pinned version. |
| **Make available before array is started** | Keeps persistent WebDAV state in a 256 MiB filesystem image on the Unraid OS drive. Temporary uploads use RAM by default. With the setting off, WebDAV uses appdata and follows the array lifecycle. |
| **Temporary upload folder** | Optional absolute path to an existing, dedicated directory on mounted storage under `/mnt` or `/srv`. Set ownership to `syncwebdav` and permissions to `0700`. Leave it blank for appdata staging or RAM staging in pre-array mode. For pre-array startup, the custom directory must already be mounted. |
| **Maximum file size (MiB)** | Visible in pre-array mode when the temporary upload folder is blank. Sets the shared RAM upload staging limit, 256 MiB by default, with a ceiling of one quarter of host RAM. Concurrent uploads share the capacity. |
| **Enable WebDAV Autostart** | Starts WebDAV at boot in pre-array mode, or at array startup in appdata mode. |

Click **Save Changes** to apply checkbox edits or **Reset** to discard them. Confirm if applying the changes requires restarting a running service. **Stop WebDAV** warns about active transfers and stops the service after confirmation. **Start WebDAV** starts it immediately using the saved settings. Start and stop leave checkbox preferences untouched.

When switching storage modes, have the array running if an existing appdata profile must be read, or if moving back to appdata. Finish active transfers before migrating. The plugin copies credentials and removes the previous profile after the new settings are saved and any required restart succeeds. If cleanup is blocked, the Settings page reports the remaining path. If you tested the earlier standalone-disk development build, keep that disk mounted for the first save so the plugin can migrate the profile. Protect the OS drive and its backups because the profile contains saved Sync session data.

For a real pre-array check, reboot with Unraid array autostart off and run the authenticated check above before starting the array.

## Network access and scope

The defaults are port `4918`, local-only access, and the Sync Folder. The example below exposes Vault to clients on the specified subnet. Substitute the IP address or subnet you trust. WebDAV uses plain HTTP, so keep the port off the public internet.

```sh
sync-webdav-unraid stop
sync-webdav-unraid configure 4918 192.168.1.0/24 vault/
sync-webdav-unraid start
```

LAN clients use `http://UNRAID_IP:4918/`. Use an empty scope (`''`) for the Sync Folder or a path such as `'Backups/Unraid/'` for a subfolder. Use `none` to return to local-only access. WebDAV clients can use the endpoint directly. A filesystem mount requires a separate client such as Rclone.

## Command reference

Run `sync-webdav-unraid <command>` from the Unraid root terminal. Mount the configured storage before signing in or starting WebDAV.

| Command | What it does |
|---|---|
| `help`, `-h`, `--help` | Displays usage. Running `sync-webdav-unraid` with no arguments also displays help. |
| `install` | Installs or repairs the pinned executable. Unraid runs this automatically during plugin installation. |
| `login` | Starts browser-based Sync.com sign-in and saves the default profile. Save the generated WebDAV password when it appears. |
| `configure PORT ALLOW SCOPE` | Saves the listener port, allowed client IPs or CIDR blocks, and Sync folder scope. Stop the service before changing settings. |
| `start` | Starts WebDAV using the saved settings. |
| `stop` | Stops WebDAV for the current boot. If autostart is enabled, it starts again at the next boot. |
| `enable` | Starts WebDAV and enables autostart after startup succeeds. |
| `disable` | Turns off WebDAV autostart and stops WebDAV. |
| `status` | Shows whether WebDAV is running and whether WebDAV autostart is enabled. |
| `logs` | Prints the last 60 lines of the most recent server log from the current boot. |
| `reset-password` | Replaces the WebDAV client password. Stop the service first, then restart it and update your clients with the new password. |
| `logout` | Removes the saved Sync.com sign-in for the default profile. Stop the service first. Run `login` to reconnect. |
| `update` | Checks or restores the plugin’s pinned executable while the service is stopped. Install a newer plugin release to change the pinned vendor version. |
| `uninstall` | Used by Unraid’s removal hook. Runs Sync’s local uninstaller and removes the service account and group. |

### Configuration examples

Stop WebDAV, apply one configuration, then start it again.

```bash
sync-webdav-unraid stop

# Default port, local access, and the full Sync Folder
sync-webdav-unraid configure 4918 none ''

# Or allow one LAN client and expose Vault
# sync-webdav-unraid configure 4918 192.168.1.25 vault/

# Or expose a specific folder to local clients
# sync-webdav-unraid configure 4918 none 'Backups/Unraid/'

sync-webdav-unraid start
```

Use `none` for local access, or enter a comma-separated list of trusted IP addresses or CIDR blocks. WebDAV uses plain HTTP, so keep the listener off the public internet.

## Maintenance

- Upgrading from an older plugin moves the existing service account out of the shared `users` group while preserving its UID and saved Sync profile. If the service is running, the plugin restarts it to apply the new group.

- The plugin pins the executable by default. The vendor updater is used only when **Enable auto updates** is checked.
- `sync-webdav-unraid disable` stops the service and turns off WebDAV autostart.
- Stop the service before running `sync-webdav-unraid reset-password`, `sync-webdav-unraid logout`, or `sync-webdav-unraid update`. Start it again after rotating credentials or updating.
- Remove the plugin from the Unraid Plugins page or run `plugin remove sync-webdav-unraid.plg`. With the configured storage mounted, removal stops the service and runs the SHA-256-pinned Sync uninstaller under the dedicated account. This deletes local Sync profiles, sign-in sessions, and WebDAV passwords. The plugin then removes the account, its private group, and the cached executables. Files on Sync.com remain available through Sync. Reinstalling requires signing in again.
- Back up the profile and the plugin configuration under `/boot/config/plugins/sync-webdav-unraid`. Protect the profile backup because it contains saved session data. Stop WebDAV before taking a filesystem-level backup of the boot profile image.

Run `python3 build.py` after editing the sources to regenerate the standalone manifest. Sync.com supplies its binary at installation time.

## License

The plugin code, documentation, and generated `.plg` are licensed under the [MIT License](LICENSE). The Sync.com WebDAV server is downloaded at installation and is governed by Sync.com’s terms.

[Sync.com WebDAV Guide for Linux](https://help.sync.com/hc/en-us/articles/51295382529043-WebDAV-Guide-for-Linux)
