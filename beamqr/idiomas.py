"""Idiomas. El código está escrito en español; aquí está su traducción al inglés."""
import json
from pathlib import Path

AJUSTES = Path.home() / ".twilight.json"  # solo guarda el idioma, nunca contraseñas
IDIOMAS = {"en": "English", "es": "Español"}


def _leer():
    try:
        codigo = json.loads(AJUSTES.read_text(encoding="utf-8"))["idioma"]
        return codigo if codigo in IDIOMAS else "en"
    except (OSError, ValueError, KeyError, TypeError):
        return "en"  # por defecto, inglés


actual = _leer()


def cambiar(codigo):
    global actual
    actual = codigo
    try:
        AJUSTES.write_text(json.dumps({"idioma": codigo}), encoding="utf-8")
    except OSError:
        pass  # si no se puede guardar, vale hasta cerrar la app


def tr(texto):
    return EN.get(texto, texto) if actual == "en" else texto


EN = {'Windows configurado': 'Windows configured',
      'Linux configurado': 'Linux configured',
      '⚠ Configurar Windows': '⚠ Set up Windows',
      '⚠ Configurar Linux': '⚠ Set up Linux',
      'Al día': 'Up to date',
      'No se pudo comprobar': 'Could not check',
      'Recordar sesión': 'Remember me',
      'Olvidar sesión': 'Forget session',
      'No hay un llavero del sistema disponible para guardar la sesión.': 'No system keyring is available to save the session.',
      'Sunshine: sin actualizaciones': 'Sunshine: up to date',
      'Sunshine: no se pudo comprobar': 'Sunshine: could not check',
      'Sunshine: buscando…': 'Sunshine: checking…',
      'No encuentro una terminal. Ejecuta a mano': 'No terminal found. Run this manually',
      'No encuentro Tailscale. ¿Está instalado?': 'Tailscale not found. Is it installed?',
      'Tailscale no está conectado. Ábrelo e inicia sesión.': 'Tailscale is not connected. Open it and sign in.',
      'Tailscale no me ha dado ninguna IP.': 'Tailscale returned no IP address.',
      'Tailscale no respondió bien': 'Tailscale did not respond properly',
      'solo se descarga por https': 'only https downloads are allowed',
      'la descarga está incompleta o alterada': 'the download is incomplete or altered',
      "No encuentro winget. Actualiza 'Instalador de aplicación' en Microsoft Store.": "winget not found. Update 'App Installer' from Microsoft Store.",
      'Actualizar TwilightPair': 'Update TwilightPair',
      'Descargando…': 'Downloading…',
      'TwilightPair se descargará y se reiniciará. ¿Continuar?': 'TwilightPair will download the update and restart. Continue?',
      'No se pudo actualizar TwilightPair.': 'TwilightPair could not be updated.',
      'Copiar usuario': 'Copy username',
      'Mostrar u ocultar': 'Show or hide',
      'Emparejar nuevo dispositivo': 'Pair new device',
      'No está instalado': 'Not installed',
      'Instalar': 'Install',
      'No está conectado': 'Not connected',
      'Abrir Tailscale': 'Open Tailscale',
      'Falta iniciar sesión o crear cuenta': 'Sign in or create an account',
      'Iniciar sesión': 'Sign in',
      'No está en marcha': 'Not running',
      'Falta crear tu usuario': 'Create your user',
      'Crear usuario': 'Create user',
      'Configurar Linux': 'Set up Linux',
      'Configurar Windows': 'Set up Windows',
      'Configurar': 'Settings',
      'Revisando…': 'Checking…',
      'Desconocido': 'Unknown',
      'Conectado (Listo)': 'Connected (Ready)',
      'En ejecución (Listo)': 'Running (Ready)',
      'Panel de Control': 'Control Panel',
      'En línea / Listo': 'Online / Ready',
      'Falta preparar': 'Setup needed',
      'Servicios': 'Services',
      'Servidor de streaming activo': 'Streaming server active',
      'Credenciales de Sunshine': 'Sunshine credentials',
      'Usuario de Sunshine': 'Sunshine username',
      'Contraseña': 'Password',
      'Sin actualizaciones': 'Up to date',
      'Buscando…': 'Checking…',
      'Actualizar Sunshine': 'Update Sunshine',
      'Reintentar búsqueda': 'Check again',
      'Actualizando…': 'Updating…',
      'Dispositivos emparejados': 'Paired devices',
      'Emparejar nuevo dispositivo': 'Pair new device',
      'Cancelar solicitud': 'Cancel request',
      'Escribe tu usuario y contraseña para verlos.': 'Enter your username and password to see them.',
      'No hay ninguno.': 'None yet.',
      'Conectado': 'Connected',
      'Emparejado': 'Paired',
      'Desemparejar': 'Unpair',
      'Dispositivo': 'Device',
      'Móvil': 'Phone',
      'Laptop': 'Laptop',
      'PC de escritorio': 'Desktop PC',
      'Copiar enlace': 'Copy link',
      'Aprobar': 'Approve',
      'Rechazar': 'Reject',
      '¿Emparejar este dispositivo?': 'Pair this device?',
      'Podrá controlar este PC. Aprueba solo si acabas de enviar tú el PIN.': 'It will be able to control this PC. Approve only if you just sent the PIN.',
      'Escanea o comparte el enlace': 'Scan or share the link',
      'Emparejado. Vuelve a Moonlight.': 'Paired. Go back to Moonlight.',
      'No se pudo emparejar.': 'Pairing failed.',
      'Emparejando…': 'Pairing…',
      'El otro dispositivo necesita Tailscale.': 'The other device needs Tailscale.',
      'Antes tienen que estar listos Tailscale y Sunshine.': 'Tailscale and Sunshine must be ready first.',
      'Solicitud cancelada.': 'Request cancelled.',
      'Sunshine no tenía solicitudes pendientes.': 'Sunshine had no pending requests.',
      'Revisa usuario y contraseña.': 'Check username and password.',
      'No se pudo completar la configuración.': 'Setup could not be completed.',
      'Windows no concedió el permiso.': 'Windows did not grant permission.',
      'No se pudo instalar. Mira los mensajes de la terminal.': 'Installation failed. Check the terminal messages.',
      'No se pudo actualizar Sunshine.': 'Sunshine could not be updated.',
      'Actualizar cortará la transmisión en curso. ¿Continuar?': 'Updating will interrupt the current stream. Continue?',
      'En Arch se actualizará todo el sistema.': 'On Arch the whole system will be updated.',
      'Aprueba en el PC': 'Approve on the PC',
      'Esperando tu respuesta.': 'Waiting for your answer.',
      'Emparejando': 'Pairing',
      'Un momento.': 'One moment.',
      'Vuelve a Moonlight.': 'Go back to Moonlight.',
      'No se pudo emparejar': 'Pairing failed',
      'Repite desde Moonlight y escanea el QR nuevo.': 'Try again from Moonlight and scan the new QR.',
      'La solicitud caducó': 'The request expired',
      'Rechazado en el PC': 'Rejected on the PC',
      'Conecta tu dispositivo': 'Connect your device',
      'En Moonlight, añade este PC:': 'In Moonlight, add this PC:',
      'Selecciónalo y memoriza el PIN. Deja la solicitud abierta.': 'Select it and remember the PIN. Keep the request open.',
      'Vuelve aquí y envíalo.': 'Come back here and send it.',
      'Nombre del nuevo dispositivo': 'New device name',
      'Tipo de dispositivo': 'Device type',
      'Enviar PIN': 'Send PIN',
      'El PIN son 4 números.': 'The PIN is 4 digits.',
      'Sunshine no ve tu solicitud. Selecciona el PC en Moonlight otra vez.': 'Sunshine cannot see your request. Select the PC in Moonlight again.',
      'Hay otra solicitud esperando en el PC.': 'Another request is waiting on the PC.',
      'Este QR ya no sirve': 'This QR is no longer valid',
      'Escanea el que aparece ahora en el PC.': 'Scan the one now shown on the PC.',
      'Código QR': 'QR code',
      'Enlace copiado': 'Link copied',
      'Selecciona y copia el texto': 'Select and copy the text',
      'El otro dispositivo necesita Tailscale con acceso a este PC.': 'The other device needs Tailscale with access to this PC.',
      'Se sustituirá su emparejamiento anterior.': 'Its previous pairing will be replaced.',
      'Aprueba solo si acabas de enviar tú el PIN.': 'Approve only if you just sent the PIN.',
      'Podrá controlar este PC.': 'It will be able to control this PC.',
      'con IP': 'with IP',
      'usuario o contraseña incorrectos': 'wrong username or password',
      'Sunshine respondió': 'Sunshine replied',
      'No puedo hablar con Sunshine. ¿Está abierto?': 'Cannot reach Sunshine. Is it running?',
      'Sunshine no pudo desemparejar ese dispositivo': 'Sunshine could not unpair that device'}
