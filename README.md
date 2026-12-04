# Sync.com WebDAV for Unraid

This plugin installs Sync.com’s official Linux WebDAV server and runs it as `syncwebdav` with a private primary group and no supplementary groups. It targets Unraid 7 on x86-64 and uses the `appdata` user share for the Sync session and temporary upload files. Start the array and make sure the `appdata` share exists before setup. Keep that share private.

## Install and sign in

Copy [`sync-webdav-unraid.plg`](sync-webdav-unraid.plg) to your server, keeping the filename. From the Unraid root terminal, run the following with the actual path to the file.

```sh
plugin install /path/to/sync-webdav-unraid.plg
sync-webdav-unraid login
sync-webdav-unraid enable
```

During login, open the Sync.com URL in your browser and paste the authorization code into the Unraid terminal. Save the generated WebDAV password when it appears. Plugin installation detects the server CPU and downloads the matching Sync WebDAV 1.2.3 Linux executable (x86-64 or ARM64). It checks the binary against the SHA-256 pinned in the plugin, then installs it before sign-in. The verified download is cached on the boot drive for use after reboot.

Connect a WebDAV client running on Unraid to `http://127.0.0.1:4918/` with username `sync` and the generated password. To verify authenticated access, run the following from the server. Curl prompts for the password. A successful folder listing returns HTTP 207.

```sh
curl --noproxy '*' --user sync -X PROPFIND -H 'Depth: 1' -i http://127.0.0.1:4918/
```

The Settings page displays status and setup commands. `sync-webdav-unraid status` and `sync-webdav-unraid logs` show the current state and the most recent startup log. Stop and start the array to check autostart after setup.

## Network access and scope

The defaults are port `4918`, local-only access, and the Sync Folder. The example below exposes Vault to clients on the specified subnet. Substitute the IP address or subnet you trust. WebDAV uses plain HTTP, so keep the port off the public internet.

```sh
sync-webdav-unraid stop
sync-webdav-unraid configure 4918 192.168.1.0/24 vault/
sync-webdav-unraid start
```

LAN clients use `http://UNRAID_IP:4918/`. Use an empty scope (`''`) for the Sync Folder or a path such as `'Backups/Unraid/'` for a subfolder. Use `none` to return to local-only access. WebDAV clients can use the endpoint directly. A filesystem mount requires a separate client such as Rclone.

## Command reference

Run `sync-webdav-unraid <command>` from the Unraid root terminal. Start the array and make sure the `appdata` share is available before signing in or starting WebDAV.

| Command | What it does |
|---|---|
| `help`, `-h`, `--help` | Displays usage. Running `sync-webdav-unraid` with no arguments also displays help. |
| `install` | Installs or repairs the pinned executable. Unraid runs this automatically during plugin installation. |
| `login` | Starts browser-based Sync.com sign-in and saves the default profile. Save the generated WebDAV password when it appears. |
| `configure PORT ALLOW SCOPE` | Saves the listener port, allowed client IPs or CIDR blocks, and Sync folder scope. Stop the service before changing settings. |
| `start` | Starts WebDAV using the saved settings. The existing array autostart preference stays in effect. |
| `stop` | Stops WebDAV for the current array session. If autostart is enabled, the service starts again the next time the array starts. |
| `enable` | Starts WebDAV and enables autostart after startup succeeds. |
| `disable` | Turns off array autostart and stops WebDAV. |
| `status` | Shows whether WebDAV is running and whether array autostart is enabled. |
| `logs` | Prints the last 60 lines of the most recent server log from the current boot. |
| `reset-password` | Replaces the WebDAV client password. Stop the service first, then restart it and update your clients with the new password. |
| `logout` | Removes the saved Sync.com sign-in for the default profile. Stop the service first. Run `login` to reconnect. |
| `update` | Checks or restores the plugin’s pinned executable while the service is stopped. Install a newer plugin release to change the pinned vendor version. |
| `uninstall` | Used by Unraid’s removal hook. Runs Sync’s local uninstaller and removes the service account and group. |
| `array-start` | Used by Unraid’s array startup hook. Starts WebDAV when autostart is enabled. |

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

- The plugin turns vendor automatic updates off before starting WebDAV. The plugin release controls the executable version.
- `sync-webdav-unraid disable` stops the service and turns off array autostart.
- Stop the service before running `sync-webdav-unraid reset-password`, `sync-webdav-unraid logout`, or `sync-webdav-unraid update`. Start it again after rotating credentials or updating.
- Remove the plugin from the Unraid Plugins page or run `plugin remove sync-webdav-unraid.plg`. With the array started, removal stops the service and runs the SHA-256-pinned Sync uninstaller under the dedicated account. This deletes local Sync profiles, sign-in sessions, and WebDAV passwords. The plugin then removes the account, its private group, and the cached executables. Files on Sync.com remain available through Sync. Reinstalling requires signing in again.
- Back up both directories together if moving the setup, and protect the backup as it contains saved session data.

Run `python3 build.py` after editing the sources to regenerate the standalone manifest. Sync.com supplies its binary at installation time.

## License

The plugin code, documentation, and generated `.plg` are licensed under the [MIT License](LICENSE). The Sync.com WebDAV server is downloaded at installation and is governed by Sync.com’s terms.

[Sync.com WebDAV Guide for Linux](https://help.sync.com/hc/en-us/articles/51295382529043-WebDAV-Guide-for-Linux)
