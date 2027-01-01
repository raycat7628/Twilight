"""Languages. The code is written in English; this is the Spanish translation."""
import json
from pathlib import Path

SETTINGS = Path.home() / ".twilight.json"  # stores only the language, never passwords
LANGUAGES = {"en": "English", "es": "Español"}


def _read():
    try:
        code = json.loads(SETTINGS.read_text(encoding="utf-8"))["idioma"]
        return code if code in LANGUAGES else "en"
    except (OSError, ValueError, KeyError, TypeError):
        return "en"  # English by default


current = _read()


def set_language(code):
    global current
    current = code
    try:
        SETTINGS.write_text(json.dumps({"idioma": code}), encoding="utf-8")
    except OSError:
        pass  # if it cannot be saved, it lasts until the app closes


def tr(text):
    return ES.get(text, text) if current == "es" else text


ES = {'Windows configured': 'Windows configurado',
      'Linux configured': 'Linux configurado',
      '⚠ Set up Windows': '⚠ Configurar Windows',
      '⚠ Set up Linux': '⚠ Configurar Linux',
      'Up to date': 'Sin actualizaciones',
      'Could not check': 'No se pudo comprobar',
      'Remember me': 'Recordar sesión',
      'Forget session': 'Olvidar sesión',
      'No system keyring is available to save the session.': 'No hay un llavero del sistema disponible para guardar la sesión.',
      'Sunshine: up to date': 'Sunshine: sin actualizaciones',
      'Sunshine: could not check': 'Sunshine: no se pudo comprobar',
      'Sunshine: checking…': 'Sunshine: buscando…',
      'No terminal found. Run this manually': 'No encuentro una terminal. Ejecuta a mano',
      'Tailscale not found. Is it installed?': 'No encuentro Tailscale. ¿Está instalado?',
      'Tailscale is not connected. Open it and sign in.': 'Tailscale no está conectado. Ábrelo e inicia sesión.',
      'Tailscale returned no IP address.': 'Tailscale no me ha dado ninguna IP.',
      'Tailscale did not respond properly': 'Tailscale no respondió bien',
      'only https downloads are allowed': 'solo se descarga por https',
      'the download is incomplete or altered': 'la descarga está incompleta o alterada',
      "winget not found. Update 'App Installer' from Microsoft Store.": "No encuentro winget. Actualiza 'Instalador de aplicación' en Microsoft Store.",
      'Update TwilightPair': 'Actualizar TwilightPair',
      'Updated by your package manager': 'La actualiza tu gestor de paquetes',
      'Downloading…': 'Descargando…',
      'TwilightPair will download the update and restart. Continue?': 'TwilightPair se descargará y se reiniciará. ¿Continuar?',
      'TwilightPair could not be updated.': 'No se pudo actualizar TwilightPair.',
      'Copy username': 'Copiar usuario',
      'Show or hide': 'Mostrar u ocultar',
      'Pair new device': 'Emparejar nuevo dispositivo',
      'Not installed': 'No está instalado',
      'Install': 'Instalar',
      'Not connected': 'No está conectado',
      'Open Tailscale': 'Abrir Tailscale',
      'Sign in or create an account': 'Falta iniciar sesión o crear cuenta',
      'Sign in': 'Iniciar sesión',
      'Not running': 'No está en marcha',
      'Create your user': 'Falta crear tu usuario',
      'Create user': 'Crear usuario',
      'Set up Linux': 'Configurar Linux',
      'Set up Windows': 'Configurar Windows',
      'Settings': 'Configurar',
      'Checking…': 'Buscando…',
      'Unknown': 'Desconocido',
      'Connected (Ready)': 'Conectado (Listo)',
      'Running (Ready)': 'En ejecución (Listo)',
      'Control Panel': 'Panel de Control',
      'Online / Ready': 'En línea / Listo',
      'Setup needed': 'Falta preparar',
      'Services': 'Servicios',
      'Streaming server active': 'Servidor de streaming activo',
      'Sunshine credentials': 'Credenciales de Sunshine',
      'Sunshine username': 'Usuario de Sunshine',
      'Password': 'Contraseña',
      'Update Sunshine': 'Actualizar Sunshine',
      'Check again': 'Reintentar búsqueda',
      'Updating…': 'Actualizando…',
      'Paired devices': 'Dispositivos emparejados',
      'Cancel request': 'Cancelar solicitud',
      'Enter your username and password to see them.': 'Escribe tu usuario y contraseña para verlos.',
      'None yet.': 'No hay ninguno.',
      'Connected': 'Conectado',
      'Paired': 'Emparejado',
      'Unpair': 'Desemparejar',
      'Device': 'Dispositivo',
      'Phone': 'Móvil',
      'Desktop PC': 'PC de escritorio',
      'Copy link': 'Copiar enlace',
      'Approve': 'Aprobar',
      'Reject': 'Rechazar',
      'Pair this device?': '¿Emparejar este dispositivo?',
      'It will be able to control this PC. Approve only if you just sent the PIN.': 'Podrá controlar este PC. Aprueba solo si acabas de enviar tú el PIN.',
      'Scan or share the link': 'Escanea o comparte el enlace',
      'Paired. Go back to Moonlight.': 'Emparejado. Vuelve a Moonlight.',
      'Pairing failed.': 'No se pudo emparejar.',
      'Pairing…': 'Emparejando…',
      'The other device needs Tailscale.': 'El otro dispositivo necesita Tailscale.',
      'Tailscale and Sunshine must be ready first.': 'Antes tienen que estar listos Tailscale y Sunshine.',
      'Request cancelled.': 'Solicitud cancelada.',
      'Sunshine had no pending requests.': 'Sunshine no tenía solicitudes pendientes.',
      'Check username and password.': 'Revisa usuario y contraseña.',
      'Setup could not be completed.': 'No se pudo completar la configuración.',
      'Windows did not grant permission.': 'Windows no concedió el permiso.',
      'Installation failed. Check the terminal messages.': 'No se pudo instalar. Mira los mensajes de la terminal.',
      'Sunshine could not be updated.': 'No se pudo actualizar Sunshine.',
      'Updating will interrupt the current stream. Continue?': 'Actualizar cortará la transmisión en curso. ¿Continuar?',
      'On Arch the whole system will be updated.': 'En Arch se actualizará todo el sistema.',
      'Approve on the PC': 'Aprueba en el PC',
      'Waiting for your answer.': 'Esperando tu respuesta.',
      'Pairing': 'Emparejando',
      'One moment.': 'Un momento.',
      'Go back to Moonlight.': 'Vuelve a Moonlight.',
      'Pairing failed': 'No se pudo emparejar',
      'Try again from Moonlight and scan the new QR.': 'Repite desde Moonlight y escanea el QR nuevo.',
      'The request expired': 'La solicitud caducó',
      'Rejected on the PC': 'Rechazado en el PC',
      'Connect your device': 'Conecta tu dispositivo',
      'In Moonlight, add this PC:': 'En Moonlight, añade este PC:',
      'Select it and remember the PIN. Keep the request open.': 'Selecciónalo y memoriza el PIN. Deja la solicitud abierta.',
      'Come back here and send it.': 'Vuelve aquí y envíalo.',
      'New device name': 'Nombre del nuevo dispositivo',
      'Device type': 'Tipo de dispositivo',
      'Send PIN': 'Enviar PIN',
      'The PIN is 4 digits.': 'El PIN son 4 números.',
      'Sunshine cannot see your request. Select the PC in Moonlight again.': 'Sunshine no ve tu solicitud. Selecciona el PC en Moonlight otra vez.',
      'Another request is waiting on the PC.': 'Hay otra solicitud esperando en el PC.',
      'This QR is no longer valid': 'Este QR ya no sirve',
      'Scan the one now shown on the PC.': 'Escanea el que aparece ahora en el PC.',
      'QR code': 'Código QR',
      'Link copied': 'Enlace copiado',
      'Select and copy the text': 'Selecciona y copia el texto',
      'The other device needs Tailscale with access to this PC.': 'El otro dispositivo necesita Tailscale con acceso a este PC.',
      'Its previous pairing will be replaced.': 'Se sustituirá su emparejamiento anterior.',
      'Approve only if you just sent the PIN.': 'Aprueba solo si acabas de enviar tú el PIN.',
      'It will be able to control this PC.': 'Podrá controlar este PC.',
      'with IP': 'con IP',
      'wrong username or password': 'usuario o contraseña incorrectos',
      'Sunshine replied': 'Sunshine respondió',
      'Cannot reach Sunshine. Is it running?': 'No puedo hablar con Sunshine. ¿Está abierto?',
      'Sunshine could not unpair that device': 'Sunshine no pudo desemparejar ese dispositivo',
      'Trusted devices': 'Dispositivos de confianza',
      'Trusted device': 'Dispositivo de confianza',
      'Add trusted device': 'Añadir de confianza',
      'Revoke': 'Revocar',
      'Code': 'Código',
      'They can switch on the QR and approve access, like this PC.': 'Pueden activar el QR y aprobar accesos, igual que este PC.',
      'Approve only if the device shows the same code. It will be able to let others in.': 'Aprueba solo si el dispositivo muestra el mismo código. Podrá dar acceso a otros.',
      'Scan with the device you trust': 'Escanéalo con tu dispositivo de confianza',
      'First save your Sunshine session with "Remember me".': 'Antes guarda tu sesión de Sunshine con "Recordar sesión".',
      'This device is not trusted': 'Este dispositivo no es de confianza',
      'Add this device as trusted': 'Añadir este dispositivo como de confianza',
      'Ask the PC': 'Pedir al PC',
      'Confirm on the PC': 'Confirma en el PC',
      'Switch on the QR': 'Activar el QR',
      'Switch off the QR': 'Apagar el QR'}
