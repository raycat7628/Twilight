"""Temporary guests: share this PC through Tailscale for a while, then take it back."""
import json
import os
import ssl
import subprocess
import time
import urllib.request
from pathlib import Path

from . import devices, tailscale
from .i18n import tr

API = "https://api.tailscale.com/api/v2"
STATE = Path.home() / ".twilightpair-guest.json"  # no secrets: survives a restart


def certificates():
    """The binary is built on Ubuntu: point it at the certificates of other distributions."""
    context = ssl.create_default_context()
    for path in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"):
        if os.path.isfile(path):
            context.load_verify_locations(path)
    return context


def call(token, path, body=None, method=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(API + path, data, method=method, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=20, context=certificates()) as reply:
        return json.loads(reply.read() or b"null")


def status():
    output = subprocess.run(
        [tailscale._buscar_ejecutable(), "status", "--json"], capture_output=True,
        encoding="utf-8", timeout=10, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    return json.loads(output)


def sharees(data):
    """IPs of devices that belong to people this PC is shared with."""
    return {ip for peer in (data.get("Peer") or {}).values() if peer.get("ShareeNode")
            for ip in peer.get("TailscaleIPs", []) if "." in ip}


def load():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(session):
    if session:
        STATE.write_text(json.dumps(session), encoding="utf-8")
    else:
        STATE.unlink(missing_ok=True)


def invite(token, minutes):
    """Creates a single-use share link. The clock starts now, so it fails closed."""
    data = status()
    reply = call(token, f"/device/{data['Self']['ID']}/device-invites",
                 [{"multiUse": False, "allowExitNode": False}])[0]
    session = {"invite": reply["id"], "url": reply["inviteUrl"],
               "expires": time.time() + minutes * 60,
               "before": sorted(sharees(data))}  # older shares are never touched
    save(session)
    return session


def expel(session, token, sunshine, status=status, call=call):
    """Returns "" when fully done, or a warning. Raises (and can be retried) if a step fails."""
    guests = sharees(status()) - set(session["before"])
    if sunshine:
        sunshine.cerrar_app()  # ends what is being streamed right now
        for client in sunshine.clientes():
            if devices.partes(client.get("name", ""))[1] in guests:
                sunshine.desemparejar(client["uuid"])
    call(token, f"/device-invites/{session['invite']}", method="DELETE")
    if not sunshine:
        return tr("Access removed, but unpair the guest by hand: no Sunshine session.")
    if not guests:
        return tr("The guest device could not be identified. Check the paired devices.")
    time.sleep(5)
    if guests & sharees(status()):
        return tr("The guest still appears in Tailscale. Remove the share in the admin console.")
    return ""
