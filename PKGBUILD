pkgname=mic-monitor
pkgver=1.0.0
pkgrel=1
pkgdesc="PipeWire sidetone controller with dynamic volume and GTK GUI"
arch=('any')
url="https://github.com/YOUR_USERNAME/mic-monitor"
license=('MIT')
depends=('python' 'python-wxpython' 'pipewire' 'pipewire-pulse' 'libpulse')
optdepends=('pipewire-jack: JACK support')
source=("$pkgname-$pkgver.tar.gz::$url/archive/v$pkgver.tar.gz")
sha256sums=('SKIP')

package() {
    cd "$srcdir/$pkgname-$pkgver"

    install -Dm755 scripts/mic-monitor-link \
        "$pkgdir/usr/bin/mic-monitor-link"

    install -dm755 "$pkgdir/usr/lib/mic-monitor"
    cp -r mic_monitor "$pkgdir/usr/lib/mic-monitor/"

    cat > "$srcdir/mic-monitor-gui" << 'EOF'
#!/bin/bash
export PYTHONPATH="/usr/lib/mic-monitor:$PYTHONPATH"
exec python3 -m mic_monitor "$@"
EOF
    install -Dm755 "$srcdir/mic-monitor-gui" \
        "$pkgdir/usr/bin/mic-monitor-gui"

    install -Dm644 systemd/mic-monitor.service \
        "$pkgdir/usr/lib/systemd/user/mic-monitor.service"

    install -Dm644 LICENSE \
        "$pkgdir/usr/share/licenses/$pkgname/LICENSE"

    install -Dm644 README.md \
        "$pkgdir/usr/share/doc/$pkgname/README.md"
}
