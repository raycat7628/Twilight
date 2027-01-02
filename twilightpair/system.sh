#!/usr/bin/env bash
# Linux counterpart of repair.ps1 + winget. Does only what is written here.
# Usage: system.sh install|update|setup|login [program|port]
set -u

t() { if [ "${TW_LANG:-en}" = es ]; then echo "$2"; else echo "$1"; fi; }

root() {
    if [ "$(id -u)" = 0 ]; then "$@"
    elif command -v sudo >/dev/null && id -nG | grep -Eqw 'sudo|wheel'; then sudo "$@"
    else pkexec "$@"
    fi
}

. /etc/os-release
case " $ID ${ID_LIKE:-} " in
    *" arch "*) FAMILIA=arch ;;
    *" debian "*) FAMILIA=debian ;;
    *) t "Unsupported distribution: $ID (only Arch, Debian and derivatives)" "Distribución no soportada: $ID (solo Arch, Debian y derivadas)"; exit 1 ;;
esac

descargar_y_ejecutar() {  # $1 = official URL, $2... = how to run it
    local url=$1 guion resultado; shift
    command -v curl >/dev/null || root apt-get install -y curl || return 1
    guion=$(mktemp) || return 1
    curl -fsSL "$url" -o "$guion" && "$@" "$guion"
    resultado=$?
    rm -f "$guion"
    return $resultado
}

instalar_tailscale() {
    if [ $FAMILIA = arch ]; then
        root pacman -Syu --needed tailscale || return 1
    else
        descargar_y_ejecutar https://tailscale.com/install.sh sh || return 1
    fi
    root systemctl enable --now tailscaled && root tailscale set --operator="$(id -un)"
}

instalar_sunshine() {
    if [ $FAMILIA = arch ]; then
        if ! grep -q '^\[lizardbyte\]' /etc/pacman.conf; then
            t "The official LizardByte repository will be added to /etc/pacman.conf." "Se añadirá el repositorio oficial de LizardByte a /etc/pacman.conf."
            t "It is not part of Arch and uses SigLevel = Optional (signatures not required)." "Es externo a Arch y usa SigLevel = Optional (no exige firma)."
            read -rp "$(t "Continue? (y/N)" "¿Continuar? (s/N)") " respuesta
            [[ "$respuesta" = [sy] ]] || return 1
            printf '\n[lizardbyte]\nSigLevel = Optional\nServer = https://github.com/LizardByte/pacman-repo/releases/latest/download\n' |
                root tee -a /etc/pacman.conf >/dev/null || return 1
        fi
        # pacman-contrib provides checkupdates, to look for versions without permissions.
        root pacman -Syu --needed lizardbyte/sunshine pacman-contrib
    else
        descargar_y_ejecutar https://dl.cloudsmith.io/public/lizardbyte/stable/cfg/setup/bash.deb.sh root bash &&
            root apt-get update && root apt-get install sunshine
    fi
}

actualizar() {
    if [ $FAMILIA = arch ]; then
        # Arch cannot update a single package: the whole system is updated.
        root pacman -Syu
    else
        root apt-get update && root apt-get install --only-upgrade sunshine
    fi
}

cortafuegos() {
    local puerto=$1 red=100.64.0.0/10 p
    local tcp="$puerto 47984 47989 48010" udp="47998:48000 48002 48010"
    if systemctl is-active --quiet ufw; then
        for p in $tcp; do root ufw allow from $red to any port "$p" proto tcp || return 1; done
        for p in $udp; do root ufw allow from $red to any port "$p" proto udp || return 1; done
    elif systemctl is-active --quiet firewalld; then
        regla() { root firewall-cmd --permanent \
            --add-rich-rule="rule family=ipv4 source address=$red port port=$1 protocol=$2 accept"; }
        for p in $tcp; do regla "$p" tcp; done
        for p in $udp; do regla "${p/:/-}" udp; done
        root firewall-cmd --reload
    else
        t "Neither ufw nor firewalld is active. With your own nftables/iptables, open TCP $tcp and UDP $udp." "No hay ufw ni firewalld activos. Si usas nftables/iptables propios, abre TCP $tcp y UDP $udp."
    fi
}

configurar() {
    local fallo=0
    cortafuegos "$1" || fallo=1
    if command -v tailscale >/dev/null; then
        if root systemctl enable --now tailscaled && root tailscale set --operator="$(id -un)"
        then t "[OK] Tailscale" "[OK] Tailscale"; else t "[FAILED] Tailscale" "[FALLO] Tailscale"; fallo=1; fi
    fi
    if command -v sunshine >/dev/null; then
        # User service: no root. The name changed between versions.
        if systemctl --user enable --now app-dev.lizardbyte.app.Sunshine 2>/dev/null ||
           systemctl --user enable --now sunshine
        then t "[OK] Sunshine" "[OK] Sunshine"; else t "[FAILED] Sunshine" "[FALLO] Sunshine"; fallo=1; fi
    fi
    # The app reads this mark to show "Linux configured".
    local marca="${XDG_CONFIG_HOME:-$HOME/.config}/twilightpair/configured"
    rm -f "$marca"
    if [ $fallo = 0 ] && command -v tailscale >/dev/null && command -v sunshine >/dev/null
    then mkdir -p "$(dirname "$marca")" && touch "$marca"; fi
    return $fallo
}

SUNSHINE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/sunshine"

detener() {
    systemctl --user disable --now app-dev.lizardbyte.app.Sunshine 2>/dev/null
    systemctl --user disable --now sunshine 2>/dev/null
}

quitar_cortafuegos() {  # only the rules "setup" adds
    local red=100.64.0.0/10 p
    local tcp="8765 47984 47989 48010" udp="47998:48000 48002 48010"
    if systemctl is-active --quiet ufw; then
        for p in $tcp; do root ufw delete allow from $red to any port "$p" proto tcp || return 1; done
        for p in $udp; do root ufw delete allow from $red to any port "$p" proto udp || return 1; done
    elif systemctl is-active --quiet firewalld; then
        regla() { root firewall-cmd --permanent \
            --remove-rich-rule="rule family=ipv4 source address=$red port port=$1 protocol=$2 accept"; }
        for p in $tcp; do regla "$p" tcp; done
        for p in $udp; do regla "${p/:/-}" udp; done
        root firewall-cmd --reload
    fi
}

reiniciar() {  # $1 = backup file
    detener
    # Backup first: if it fails, nothing gets deleted.
    if [ -d "$SUNSHINE_DIR" ]; then
        (umask 077; tar -czf "$1" -C "$(dirname "$SUNSHINE_DIR")" sunshine) || return 1
    fi
    quitar_cortafuegos || return 1
    if [ $FAMILIA = arch ]; then root pacman -R sunshine || return 1
    else root apt-get purge sunshine || return 1; fi
    rm -rf "$SUNSHINE_DIR" "${XDG_CONFIG_HOME:-$HOME/.config}/twilightpair/configured"
    instalar_sunshine
}

restaurar() {  # $1 = backup file
    local temp
    temp=$(mktemp -d) || return 1
    # Unpack aside first, so a broken file does not destroy the current setup.
    tar -xzf "$1" -C "$temp" && [ -d "$temp/sunshine" ] || { rm -rf "$temp"; return 1; }
    detener
    rm -rf "$SUNSHINE_DIR" && mv "$temp/sunshine" "$SUNSHINE_DIR" || return 1
    rm -rf "$temp"
    systemctl --user enable --now app-dev.lizardbyte.app.Sunshine 2>/dev/null ||
        systemctl --user enable --now sunshine
}

desinstalar_app() {  # only our own firewall rule
    local red=100.64.0.0/10
    if systemctl is-active --quiet ufw; then
        root ufw delete allow from $red to any port 8765 proto tcp
    elif systemctl is-active --quiet firewalld; then
        root firewall-cmd --permanent --remove-rich-rule="rule family=ipv4 source address=$red port port=8765 protocol=tcp accept" &&
            root firewall-cmd --reload
    fi
}

quitar_paquete() {
    if [ $FAMILIA = arch ]; then
        ! pacman -Q "$1" >/dev/null 2>&1 || root pacman -Rns "$1"
    else
        ! dpkg -s "$1" >/dev/null 2>&1 || root apt-get purge "$1"
    fi
}

desinstalar_todo() {  # $1 = backup of the Sunshine settings
    detener
    if [ -d "$SUNSHINE_DIR" ]; then
        (umask 077; tar -czf "$1" -C "$(dirname "$SUNSHINE_DIR")" sunshine) || return 1
    fi
    quitar_cortafuegos || return 1
    quitar_paquete sunshine || return 1
    rm -rf "$SUNSHINE_DIR"
    command -v tailscale >/dev/null && root tailscale logout
    quitar_paquete tailscale
}

case "${1:-}" in
    uninstall-app) desinstalar_app ;;
    uninstall-all) desinstalar_todo "$2" ;;
    reset) reiniciar "$2" ;;
    restore) restaurar "$2" ;;
    install)
        case "${2:-}" in
            tailscale) instalar_tailscale ;;
            sunshine) instalar_sunshine ;;
            *) t "Unknown program" "Programa desconocido"; exit 1 ;;
        esac ;;
    update) actualizar ;;
    setup) configurar "${2:-8765}" ;;
    login)
        root systemctl enable --now tailscaled &&
            root tailscale set --operator="$(id -un)" && tailscale up ;;
    *) t "Usage: $0 install|update|setup|login" "Uso: $0 install|update|setup|login"; exit 1 ;;
esac
