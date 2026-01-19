import os
import json
from pathlib import Path
from typing import Dict


def load_config(config_file: str = 'config.json') -> Dict:
    # load configuration from file and/or environment variables
    config = {}
    
    # try to load from file
    config_path = Path(config_file)
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = json.load(f)
    
    # Environment variable mappings
    env_mappings = {
        'BLACKBOARD_URL': ('blackboard', 'url'),
        'BLACKBOARD_USERNAME': ('blackboard', 'username'),
        'BLACKBOARD_PASSWORD': ('blackboard', 'password'),
        'EMAIL_ENABLED': ('email', 'enabled'),
        'SMTP_SERVER': ('email', 'smtp_server'),
        'SMTP_PORT': ('email', 'smtp_port'),
        'SENDER_EMAIL': ('email', 'sender_email'),
        'SENDER_PASSWORD': ('email', 'sender_password'),
        'RECIPIENT_EMAIL': ('email', 'recipient_email'),
        'TWILIO_ENABLED': ('twilio', 'enabled'),
        'TWILIO_ACCOUNT_SID': ('twilio', 'account_sid'),
        'TWILIO_AUTH_TOKEN': ('twilio', 'auth_token'),
        'TWILIO_FROM_NUMBER': ('twilio', 'from_number'),
        'TWILIO_TO_NUMBER': ('twilio', 'to_number'),
        'DISCORD_ENABLED': ('discord', 'enabled'),
        'DISCORD_WEBHOOK_URL': ('discord', 'webhook_url'),
        'PUSHOVER_ENABLED': ('pushover', 'enabled'),
        'PUSHOVER_USER_KEY': ('pushover', 'user_key'),
        'PUSHOVER_API_TOKEN': ('pushover', 'api_token'),
    }
    
    # Override with environment variables
    for env_var, (section, key) in env_mappings.items():
        value = os.getenv(env_var)
        if value is not None:
            if section not in config:
                config[section] = {}
            
            # Convert types
            if value.lower() in ('true', 'false'):
                value = value.lower() == 'true'
            elif value.isdigit():
                value = int(value)
            
            config[section][key] = value
    
    return config