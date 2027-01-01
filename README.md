# Twilight

Pair Moonlight with Sunshine over Tailscale using a QR code.

## Download

Get the latest version from [Releases](https://github.com/raycat7628/Twilight/releases/latest):

- **Windows:** `Twilight.exe`
- **Linux (Arch and Debian based, with systemd):** `Twilight-linux-x86_64`

On Linux, make it executable first:

```bash
chmod +x Twilight-linux-x86_64
./Twilight-linux-x86_64
```

The app is not code-signed, so Windows may show a warning.

## Requirements

- **Host PC:** Sunshine and Tailscale. Twilight can help you install them.
- **Other device:** Moonlight and Tailscale, with access to the host PC.

## Pairing

1. Enter your Sunshine username and password.
2. Click **Pair new device**.
3. Scan the QR code, or copy the link to the other device.
4. In Moonlight, add the PC and select it to get a PIN.
5. Enter a device name and the PIN on the web page.
6. Approve the request on the host PC.

## Troubleshooting

- Check that Tailscale is connected on both devices.
- Run **Set up Windows** or **Set up Linux** to configure the firewall and services.
- If pairing fails, unpair only that device in Twilight and try again.

## Development

Run `Twilight.bat` on Windows or `./twilight.sh` on Linux.

Run the tests (use `python3` on Linux):

```bash
py -m unittest discover -s tests -t .
```

To publish a release, change `VERSION` in `beamqr/config.py`, commit, then run **Actions → Publicar**.

## License and disclaimer

Licensed under GPL-3.0. Twilight is an independent project, not affiliated with Sunshine, Moonlight or Tailscale.
