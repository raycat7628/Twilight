# Our Moonlight for Android: starting plan

Goal: scan the QR, approve on the host (or a trusted device), done. No typing, no PIN.

## Already done on the host
- API v1 (`docs/API.md`): the app sends the PIN itself and polls until it is approved.
- The pairing page has an "Open in app" link:
  `twilightpair://pair?host=<tailscale-ip>&port=8765&token=<token>`

## Steps for the app
1. Fork `moonlight-stream/moonlight-android`, clone with `--recurse-submodules`, build it unchanged.
2. Change `applicationId`, name and icon. Keep GPL v3 and the credits.
3. Add an activity with an intent filter for the `twilightpair://pair` scheme.
4. Validate the link: host inside `100.64.0.0/10`, port 8765. Ask the user before pairing.
5. `GET` the API, add the host, generate a PIN, start pairing in the background, `POST` the PIN.
6. Show "Approve on the PC" and poll the state.
7. Later: an in-app QR scanner.

## Where to look in Moonlight (check after forking)
- `app/src/main/java/com/limelight/PcView.java`: how pairing is started.
- `app/src/main/java/com/limelight/nvstream/http/PairingManager.java`: PIN and pairing.
- `app/src/main/java/com/limelight/preferences/AddComputerManually.java`: adding a host.
