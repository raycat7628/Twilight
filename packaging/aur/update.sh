#!/usr/bin/env bash
# Usage: ./update.sh 3.6   (on Arch, after publishing that release on GitHub)
set -e
cd "$(dirname "$(readlink -f "$0")")"
[[ "$1" =~ ^[0-9]+(\.[0-9]+)+$ ]] || { echo "Usage: $0 VERSION"; exit 1; }
sed -i "s/^pkgver=.*/pkgver=$1/; s/^pkgrel=.*/pkgrel=1/" PKGBUILD
updpkgsums                          # downloads the files and writes their sha256 (pacman-contrib)
makepkg --printsrcinfo > .SRCINFO
makepkg -f --syncdeps
namcap PKGBUILD ./*.pkg.tar.zst
echo "Install with: makepkg -si"
