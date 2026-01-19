# Blackboard Notifier - Auto-Start Installer
# Sets up the notifier to run automatically in the background

set -e

echo "Blackboard Notifier - Auto-Start Setup"
echo "========================================"

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Detect OS
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
else
    echo "Windows detected. Run install-windows.bat instead."
    exit 1
fi

echo "OS: $OS"
echo "Directory: $SCRIPT_DIR"

# Check setup
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Running setup first..."
    ./setup.sh
fi

if [ ! -f ".env" ]; then
    echo " .env file not found!"
    echo " Create it first: cp .env.example .env && nano .env"
    exit 1
fi

USER=$(whoami)

if [ "$OS" == "linux" ]; then
    echo "Installing systemd service..."
    
    cat > /tmp/blackboard-notifier.service << EOF
[Unit]
Description=Blackboard Course Notifier
After=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$SCRIPT_DIR
ExecStart=$SCRIPT_DIR/venv/bin/python main.py --daemon --interval 15
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
EOF

    sudo cp /tmp/blackboard-notifier.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable blackboard-notifier
    sudo systemctl start blackboard-notifier
    
    echo ""
    echo "Service installed!"
    echo ""
    echo "Useful commands:"
    echo "   Status: sudo systemctl status blackboard-notifier"
    echo "   Logs:   journalctl -u blackboard-notifier -f"
    echo "   Stop:   sudo systemctl stop blackboard-notifier"
    echo "   Restart: sudo systemctl restart blackboard-notifier"

elif [ "$OS" == "macos" ]; then
    echo "Installing launchd service..."
    
    mkdir -p "$HOME/Library/LaunchAgents"
    PLIST="$HOME/Library/LaunchAgents/com.blackboard-notifier.plist"
    
    cat > "$PLIST" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.blackboard-notifier</string>
    <key>ProgramArguments</key>
    <array>
        <string>$SCRIPT_DIR/venv/bin/python</string>
        <string>main.py</string>
        <string>--daemon</string>
        <string>--interval</string>
        <string>15</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$SCRIPT_DIR</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>$SCRIPT_DIR/blackboard_notifier.log</string>
    <key>StandardErrorPath</key>
    <string>$SCRIPT_DIR/blackboard_notifier.log</string>
</dict>
</plist>
EOF

    launchctl unload "$PLIST" 2>/dev/null || true
    launchctl load "$PLIST"
    
    echo ""
    echo "Service installed!"
    echo ""
    echo "Useful commands:"
    echo "   Status: launchctl list | grep blackboard"
    echo "   Logs:   tail -f $SCRIPT_DIR/blackboard_notifier.log"
    echo "   Stop:   launchctl unload ~/Library/LaunchAgents/com.blackboard-notifier.plist"
    echo "   Restart: launchctl unload ~/Library/LaunchAgents/com.blackboard-notifier.plist && launchctl load ~/Library/LaunchAgents/com.blackboard-notifier.plist"
fi

echo ""
echo " Done! Notifier is now running in the background."
echo " It will check Blackboard every 15 minutes."