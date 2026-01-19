import logging
import smtplib
from abc import ABC, abstractmethod
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List

import requests

from .models import CourseUpdate

logger = logging.getLogger(__name__)


class NotificationProvider(ABC):
    # abstract base class for notification providers
    @abstractmethod
    def send(self, updates: List[CourseUpdate]) -> bool:
        # Send notifications for the given updates
        pass


class EmailNotificationProvider(NotificationProvider):
    # Send notifications via email using SMTP
    def __init__(self, smtp_server: str, smtp_port: int, sender_email: str, 
                 sender_password: str, recipient_email: str, use_tls: bool = True):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.recipient_email = recipient_email
        self.use_tls = use_tls
    
    def send(self, updates: List[CourseUpdate]) -> bool:
        if not updates:
            return True
            
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"📚 Blackboard Update: {len(updates)} new item(s)"
            msg['From'] = self.sender_email
            msg['To'] = self.recipient_email
            
            msg.attach(MIMEText(self._create_text_content(updates), 'plain'))
            msg.attach(MIMEText(self._create_html_content(updates), 'html'))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.sendmail(self.sender_email, self.recipient_email, msg.as_string())
            
            logger.info(f"Email sent successfully to {self.recipient_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _create_text_content(self, updates: List[CourseUpdate]) -> str:
        lines = ["Blackboard Course Updates", "=" * 30, ""]
        for update in updates:
            lines.extend([
                f"Course: {update.course_name}",
                f"Type: {update.update_type.upper()}",
                f"Title: {update.title}",
                f"Description: {update.description}",
            ])
            if update.due_date:
                lines.append(f"Due Date: {update.due_date}")
            if update.url:
                lines.append(f"Link: {update.url}")
            lines.extend(["", "-" * 30, ""])
        return "\n".join(lines)
    
    def _create_html_content(self, updates: List[CourseUpdate]) -> str:
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; }}
                .header {{ background: #1a1a2e; color: white; padding: 20px; text-align: center; }}
                .update {{ border: 1px solid #ddd; margin: 10px 0; padding: 15px; border-radius: 5px; }}
                .update-type {{ display: inline-block; padding: 3px 8px; border-radius: 3px; font-size: 12px; }}
                .announcement {{ background: #e3f2fd; color: #1565c0; }}
                .content {{ background: #e8f5e9; color: #2e7d32; }}
                .grade {{ background: #fff3e0; color: #ef6c00; }}
                .assignment {{ background: #fce4ec; color: #c2185b; }}
                .course-name {{ font-weight: bold; color: #333; }}
                .due-date {{ color: #d32f2f; font-weight: bold; }}
                .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>📚 Blackboard Updates</h2>
                <p>You have {len(updates)} new update(s)</p>
            </div>
        """
        
        for update in updates:
            due_date_html = f'<p class="due-date">📅 Due: {update.due_date}</p>' if update.due_date else ''
            link_html = f'<p><a href="{update.url}">View in Blackboard →</a></p>' if update.url else ''
            
            html += f"""
            <div class="update">
                <span class="update-type {update.update_type}">{update.update_type.upper()}</span>
                <p class="course-name">{update.course_name}</p>
                <h3>{update.title}</h3>
                <p>{update.description}</p>
                {due_date_html}
                {link_html}
            </div>
            """
        
        html += """
            <div class="footer">
                <p>Sent by Blackboard Notifier 🎓</p>
            </div>
        </body>
        </html>
        """
        return html


class TwilioSMSProvider(NotificationProvider):
    # send SMS notifications via Twilio
    def __init__(self, account_sid: str, auth_token: str, from_number: str, to_number: str):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.from_number = from_number
        self.to_number = to_number
        self.api_url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    
    def send(self, updates: List[CourseUpdate]) -> bool:
        if not updates:
            return True
            
        try:
            message = self._create_sms_content(updates)
            response = requests.post(
                self.api_url,
                auth=(self.account_sid, self.auth_token),
                data={'From': self.from_number, 'To': self.to_number, 'Body': message}
            )
            
            if response.status_code == 201:
                logger.info(f"SMS sent successfully to {self.to_number}")
                return True
            else:
                logger.error(f"Twilio API error: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send SMS: {e}")
            return False
    
    def _create_sms_content(self, updates: List[CourseUpdate]) -> str:
        if len(updates) == 1:
            u = updates[0]
            msg = f"📚 {u.course_name}: {u.update_type.upper()} - {u.title}"
            if u.due_date:
                msg += f" (Due: {u.due_date})"
        else:
            msg = f"📚 {len(updates)} Blackboard updates:\n"
            for u in updates[:3]:
                msg += f"• {u.course_name[:15]}: {u.title[:20]}\n"
            if len(updates) > 3:
                msg += f"...and {len(updates) - 3} more"
        return msg[:160]


class DiscordWebhookProvider(NotificationProvider):
    # Send notifications to Discord via webhook
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
    
    def send(self, updates: List[CourseUpdate]) -> bool:
        if not updates:
            return True
            
        try:
            embeds = []
            color_map = {
                'announcement': 0x3498db,
                'content': 0x2ecc71,
                'grade': 0xf39c12,
                'assignment': 0xe74c3c
            }
            
            for update in updates:
                embed = {
                    'title': update.title,
                    'description': update.description,
                    'color': color_map.get(update.update_type, 0x95a5a6),
                    'fields': [
                        {'name': 'Course', 'value': update.course_name, 'inline': True},
                        {'name': 'Type', 'value': update.update_type.upper(), 'inline': True}
                    ],
                    'timestamp': datetime.utcnow().isoformat()
                }
                if update.due_date:
                    embed['fields'].append({'name': '📅 Due Date', 'value': update.due_date, 'inline': False})
                embeds.append(embed)
            
            for i in range(0, len(embeds), 10):
                response = requests.post(self.webhook_url, json={
                    'content': '📚 **Blackboard Updates**',
                    'embeds': embeds[i:i+10]
                })
                if response.status_code not in [200, 204]:
                    logger.error(f"Discord API error: {response.text}")
                    return False
            
            logger.info("Discord notification sent successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send Discord notification: {e}")
            return False


class PushoverProvider(NotificationProvider):
    # send push notifications via Pushover
    def __init__(self, user_key: str, api_token: str):
        self.user_key = user_key
        self.api_token = api_token
        self.api_url = "https://api.pushover.net/1/messages.json"
    
    def send(self, updates: List[CourseUpdate]) -> bool:
        if not updates:
            return True
            
        try:
            lines = []
            for u in updates:
                line = f"• {u.course_name}: {u.title}"
                if u.due_date:
                    line += f" (Due: {u.due_date})"
                lines.append(line)
            
            response = requests.post(self.api_url, data={
                'token': self.api_token,
                'user': self.user_key,
                'title': f"📚 {len(updates)} Blackboard Update(s)",
                'message': "\n".join(lines),
                'priority': 1 if any(u.update_type == 'assignment' for u in updates) else 0
            })
            
            if response.status_code == 200:
                logger.info("Pushover notification sent successfully")
                return True
            else:
                logger.error(f"Pushover API error: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send Pushover notification: {e}")
            return False