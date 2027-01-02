# Connecting a client app to TwilightPair (API v1)

The app replaces typing: it reads the QR, adds the PC and sends the PIN.
**Someone still has to approve on the host PC.**

## What the QR contains
`http://<tailscale-ip>:8765/p/<token>`

Accept it only if the scheme is `http`, the IP is inside `100.64.0.0/10`, the port is 8765
and the path starts with `/p/`. Then call `http://<ip>:8765/api/v1/p/<token>`.
Both devices must be connected to Tailscale.

## Steps
1. `GET` the API address. Expect `"app":"twilightpair"` and `"api":1`.
2. Add `host` as a PC in Moonlight.
3. Create a random 4-digit PIN and start Moonlight pairing with it. Do not wait for it to finish:
   Sunshine must be holding the request while you send the PIN.
4. `POST` the PIN (`Content-Type: application/x-www-form-urlencoded`).
5. `GET` every 2 seconds until a final state. The user approves on the host.

## Calls
| Call | Body | Reply |
|---|---|---|
| `GET` (before) | | `200 {"app","api","pc","host","state":"ready"}` |
| `POST` | `pin`, `nombre` (device name, max 30), `tipo` (`movil`, `laptop`, `pc`) | `200 {"state":"pending"}` |
| `GET` (after) | | `200 {"state":…}` |

States: `pending`, `pairing`, then one final state: `paired`, `failed`, `rejected`, `expired`.

Errors: `403 {"error":"expired"}` means scan a new QR. `400 {"error":"…"}` carries a message
for the user (wrong PIN format, Sunshine does not see the request, host busy).
If sending right after step 3 gives that second message, wait a second and try again.

## Rules
- All calls must come from the same Tailscale IP as the Moonlight pairing.
- A QR lasts 5 minutes, allows 5 attempts and queues one request.
- TwilightPair must be running with the pairing QR active.
- Never store or log the token or the PIN.

## Where it lives
`twilightpair/server.py` (`api`, `solicitar`) and `tests/test_api.py`.
