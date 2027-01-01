# Twilight

Empareja Moonlight con Sunshine a través de Tailscale.

## Requisitos
Python 3 (salvo si usas el ejecutable), Sunshine, Tailscale, y Moonlight en el otro dispositivo.

## Arrancar
- Windows: doble clic en `Twilight.bat`. Ejecutable: `construir.bat`.
- Linux (Arch y Debian, con systemd): `./twilight.sh`. Ejecutable: `bash construir.sh`.

## Emparejar
Escribe tus credenciales, pulsa "Pair new device", añade el PC en Moonlight,
envía el PIN desde la web y aprueba en el PC.

## Si falla
Desempareja solo ese dispositivo desde la lista y repite. Revisa Tailscale y el cortafuegos.

## Tests
    py -m unittest discover -s tests -t .

## Publicar una versión
Cambia VERSION en `beamqr/config.py`, sube los cambios y ejecuta Actions > Publicar.
