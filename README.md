# Twilight

Pair Moonlight with Sunshine over Tailscale using a QR code.

## Download
Get `Twilight.exe` (Windows) or `Twilight-linux-x86_64` (Arch and Debian based, with systemd) from [Releases](https://github.com/raycat7628/Twilight/releases/latest).
On Linux run `chmod +x Twilight-linux-x86_64` first. The app is not code-signed, so Windows may show a warning.

## Requirements
- Host PC: Sunshine and Tailscale (Twilight can help you install them).
- Other device: Moonlight and Tailscale, with access to the host PC.

## Pairing
1. Enter your Sunshine username and password. "Remember me" stores them in your system keyring.
2. Click **Pair new device** and scan the QR code or copy the link.
3. In Moonlight, add the PC and select it to get a PIN.
4. Enter a device name and the PIN on the web page.
5. Approve the request on the host PC.

## Troubleshooting
Check Tailscale on both devices, run **Set up Windows/Linux**, or unpair only that device and try again.

## Development
Run `Twilight.bat` or `./twilight.sh`. Tests: `python3 -m unittest discover -s tests -t .`
To release, change `VERSION` in `beamqr/config.py`, commit, then run **Actions → Publicar**.

## License
GPL-3.0. Independent project, not affiliated with Sunshine, Moonlight or Tailscale.
