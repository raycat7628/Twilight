# TwilightPair

Pair Moonlight with Sunshine over Tailscale using a QR code.

## Download
Get `TwilightPair.exe` (Windows) or `TwilightPair-linux-x86_64` (Arch and Debian based, with systemd) from [Releases](https://github.com/raycat7628/TwilightPair/releases/latest).
On Linux run `chmod +x TwilightPair-linux-x86_64` first. 
## Windows warning
The app is **not code-signed yet**, so SmartScreen may block it. Download it only from this repository and check that the hash matches the `sha256` shown on the release page:

```powershell
Get-FileHash .\TwilightPair.exe -Algorithm SHA256
```

If it matches, choose **More info → Run anyway**, or open the file's **Properties** and tick **Unblock**. On a managed PC (school or work), ask the administrator.

## Requirements
- Host PC: Sunshine and Tailscale (TwilightPair can help you install them).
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
Run `TwilightPair.bat` (Windows) or `./twilightpair.sh` (Linux). Tests: `python3 -m unittest discover -s tests -t .`

To release, push a tag; the version number comes from it:

```bash
git tag v3.6 && git push origin v3.6
```

Version 4.0 will stop publishing the old file names, so 3.3 users will need a manual download.

## License
GPL-3.0. Independent project, not affiliated with Sunshine, Moonlight or Tailscale.
