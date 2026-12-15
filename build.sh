#!/bin/sh
# Builds dist/mainuan-apps-win_<version>_all.deb from this repository.
set -e
cd "$(dirname "$0")"
VERSION=$(sed -n 's/^Version: //p' packaging/DEBIAN/control)
rm -rf build dist; mkdir -p build dist
cp -a packaging/DEBIAN build/DEBIAN
cp -a usr build/usr
find build -name __pycache__ -prune -exec rm -rf {} +
chmod 755 build/DEBIAN/postinst build/DEBIAN/postrm build/usr/lib/mainuan-apps-win/mainuan-apps-win-helper
dpkg-deb --root-owner-group -Zxz -b build "dist/mainuan-apps-win_${VERSION}_all.deb"
rm -rf build
echo "dist/mainuan-apps-win_${VERSION}_all.deb"
