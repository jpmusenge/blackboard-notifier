import time
import logging
import argparse
from datetime import datetime
from typing import List

from dotenv import load_dotenv

from src import (
    CourseUpdate,
    Database,
    BlackboardMonitor,
    load_config,
    EmailNotificationProvider,
    TwilioSMSProvider,
    DiscordWebhookProvider,
    PushoverProvider,
    NotificationProvider
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('blackboard_notifier.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class BlackboardNotifier:
    # Main notifier that orchestrates monitoring and notifications
    def __init__(self, config: dict):
        self.config = config
        self.db = Database()
        self.providers: List[NotificationProvider] = []
        self.monitor = self._create_monitor()
        self._setup_providers()
    
    def _create_monitor(self) -> BlackboardMonitor:
        # Create the Blackboard monitor
        bb = self.config.get('blackboard', {})
        return BlackboardMonitor(
            blackboard_url=bb.get('url', ''),
            username=bb.get('username', ''),
            password=bb.get('password', '')
        )
    
    def _setup_providers(self):
        # Set up notification providers based on config
        # Email
        email = self.config.get('email', {})
        if email.get('enabled'):
            self.providers.append(EmailNotificationProvider(
                smtp_server=email.get('smtp_server', 'smtp.gmail.com'),
                smtp_port=email.get('smtp_port', 587),
                sender_email=email.get('sender_email', ''),
                sender_password=email.get('sender_password', ''),
                recipient_email=email.get('recipient_email', '')
            ))
            logger.info("Email notifications enabled")
        
        # Twilio SMS
        twilio = self.config.get('twilio', {})
        if twilio.get('enabled'):
            self.providers.append(TwilioSMSProvider(
                account_sid=twilio.get('account_sid', ''),
                auth_token=twilio.get('auth_token', ''),
                from_number=twilio.get('from_number', ''),
                to_number=twilio.get('to_number', '')
            ))
            logger.info("SMS notifications enabled")
        
        # Discord
        discord = self.config.get('discord', {})
        if discord.get('enabled'):
            self.providers.append(DiscordWebhookProvider(
                webhook_url=discord.get('webhook_url', '')
            ))
            logger.info("Discord notifications enabled")
        
        # Pushover
        pushover = self.config.get('pushover', {})
        if pushover.get('enabled'):
            self.providers.append(PushoverProvider(
                user_key=pushover.get('user_key', ''),
                api_token=pushover.get('api_token', '')
            ))
            logger.info("Pushover notifications enabled")
    
    def check_for_updates(self) -> List[CourseUpdate]:
        #Check Blackboard for new updates
        logger.info("Checking Blackboard for updates...")
        
        all_updates = self.monitor.get_activity_stream()
        new_updates = []
        
        for update in all_updates:
            if self.db.save_update(update):
                new_updates.append(update)
                logger.info(f"  → New: {update.title}")
        
        logger.info(f"Found {len(new_updates)} new updates")
        return new_updates
    
    def send_notifications(self, updates: List[CourseUpdate]) -> bool:
        # Send notifications through all providers
        if not updates:
            return True
        
        if not self.providers:
            logger.warning("No notification providers configured!")
            return False
        
        success = True
        for provider in self.providers:
            try:
                if provider.send(updates):
                    for update in updates:
                        self.db.mark_as_notified(update.get_hash())
                else:
                    success = False
            except Exception as e:
                logger.error(f"Provider error: {e}")
                success = False
        
        return success
    
    def run_once(self) -> bool:
        # Run a single check cycle
        try:
            updates = self.check_for_updates()
            if updates:
                return self.send_notifications(updates)
            logger.info("No new updates")
            return True
        except Exception as e:
            logger.error(f"Error: {e}")
            return False
        finally:
            self.db.update_state('last_check', datetime.now().isoformat())
    
    def run_daemon(self, interval_minutes: int = 15):
        # Run continuously
        logger.info(f"Starting daemon (checking every {interval_minutes} min)")
        self.db.update_state('daemon_started', datetime.now().isoformat())
        
        while True:
            self.run_once()
            logger.info(f"Sleeping {interval_minutes} minutes...")
            time.sleep(interval_minutes * 60)


def main():
    parser = argparse.ArgumentParser(description='Blackboard Course Notifier')
    parser.add_argument('--config', '-c', default='config.json', help='Config file path')
    parser.add_argument('--daemon', '-d', action='store_true', help='Run continuously')
    parser.add_argument('--interval', '-i', type=int, default=15, help='Check interval (minutes)')
    parser.add_argument('--test', '-t', action='store_true', help='Send test notification')
    
    args = parser.parse_args()
    config = load_config(args.config)
    
    if not config.get('blackboard', {}).get('url'):
        logger.error("Blackboard URL not configured!")
        return 1
    
    notifier = BlackboardNotifier(config)
    
    if args.test:
        test_update = CourseUpdate(
            course_id="test",
            course_name="Test Course",
            update_type="announcement",
            title="Test Notification",
            description="If you receive this, notifications are working!",
            timestamp=datetime.now().isoformat()
        )
        notifier.db.save_update(test_update)
        print("Sending test notification...")
        if notifier.send_notifications([test_update]):
            print("Test notification sent!")
        else:
            print("Failed to send. Check your config.")
        return 0
    
    if args.daemon:
        notifier.run_daemon(args.interval)
    else:
        notifier.run_once()
    
    return 0


if __name__ == '__main__':
    exit(main())