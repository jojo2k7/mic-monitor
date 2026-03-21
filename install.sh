#!/bin/bash
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p ~/.local/bin ~/.local/lib/mic-monitor ~/.config/systemd/user

cp -r "$DIR/mic_monitor" ~/.local/lib/mic-monitor/

cp "$DIR/scripts/mic-monitor-link" ~/.local/bin/mic-monitor-link
chmod +x ~/.local/bin/mic-monitor-link

cat > ~/.local/bin/mic-monitor-gui << 'EOF'
#!/bin/bash
export PYTHONPATH="$HOME/.local/lib/mic-monitor:$PYTHONPATH"
exec python3 -m mic_monitor "$@"
EOF
chmod +x ~/.local/bin/mic-monitor-gui

cp "$DIR/systemd/mic-monitor.service" ~/.config/systemd/user/mic-monitor.service

systemctl --user daemon-reload
systemctl --user enable --now mic-monitor

echo "✓ Installed successfully"
echo "  Start GUI: mic-monitor-gui"
