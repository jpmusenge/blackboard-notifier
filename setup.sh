# Blackboard Notifier - Setup Script
set -e

echo "Blackboard Notifier Setup"
echo "============================"

# Find Python
if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    echo "Python not found. Install Python 3.8+"
    exit 1
fi

echo "✓ Found $($PYTHON --version)"

# Create virtual environment
echo "Creating virtual environment..."
$PYTHON -m venv venv

# Activate
if [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

# Create .env if needed
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ Created .env (edit this with your credentials!)"
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your credentials"
echo "  2. Test: python main.py --test"
echo "  3. Run: ./install-autostart.sh"