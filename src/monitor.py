import logging
from datetime import datetime
from typing import Optional, Dict, List

import requests
from bs4 import BeautifulSoup

from .models import CourseUpdate

logger = logging.getLogger(__name__)


class BlackboardMonitor:
    # Monitor Blackboard for course updates
    def __init__(self, blackboard_url: str, username: str, password: str):
        self.blackboard_url = blackboard_url.rstrip('/')
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.is_authenticated = False
        
    def login(self) -> bool:
        # Authenticate with Blackboard
        try:
            login_url = f"{self.blackboard_url}/webapps/login/"
            
            # Get login page for CSRF tokens
            response = self.session.get(login_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Prepare login data
            login_data = {
                'user_id': self.username,
                'password': self.password,
                'login': 'Login',
                'action': 'login',
                'new_loc': ''
            }
            
            # Add hidden fields
            for hidden_input in soup.find_all('input', {'type': 'hidden'}):
                name = hidden_input.get('name')
                value = hidden_input.get('value', '')
                if name and name not in login_data:
                    login_data[name] = value
            
            # Submit login
            response = self.session.post(login_url, data=login_data, allow_redirects=True)
            
            if 'logout' in response.text.lower() or 'sign out' in response.text.lower():
                self.is_authenticated = True
                logger.info("Successfully logged into Blackboard")
                return True
            else:
                logger.error("Login failed - check credentials")
                return False
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False
    
    def get_activity_stream(self) -> List[CourseUpdate]:
        # Get recent activity from Blackboard
        if not self.is_authenticated:
            if not self.login():
                return []
        
        updates = []
        try:
            stream_url = f"{self.blackboard_url}/webapps/streamViewer/streamViewer"
            params = {'cmd': 'view', 'streamName': 'alerts', 'globalNavigation': 'false'}
            
            response = self.session.get(stream_url, params=params)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Parse activity items
            activity_items = soup.find_all(
                ['div', 'li'], 
                class_=lambda x: x and 'activity' in x.lower() if x else False
            )
            
            for item in activity_items:
                update = self._parse_activity_item(item)
                if update:
                    updates.append(update)
            
            logger.info(f"Found {len(updates)} activity items")
            return updates
            
        except Exception as e:
            logger.error(f"Error fetching activity stream: {e}")
            return []
    
    def _parse_activity_item(self, item) -> Optional[CourseUpdate]:
        # Parse an activity item from the stream
        try:
            # Extract course name
            course_elem = item.find(
                ['a', 'span'], 
                class_=lambda x: x and 'course' in x.lower() if x else False
            )
            course_name = course_elem.get_text(strip=True) if course_elem else "Unknown Course"
            course_id = ""
            if course_elem and course_elem.get('href'):
                course_id = course_elem.get('href').split('course_id=')[-1].split('&')[0]
            
            # Extract title
            title_elem = item.find(
                ['h3', 'h4', 'a', 'span'], 
                class_=lambda x: x and 'title' in x.lower() if x else False
            )
            title = title_elem.get_text(strip=True) if title_elem else "New Update"
            
            # Extract description
            desc_elem = item.find(
                ['p', 'div', 'span'], 
                class_=lambda x: x and ('desc' in x.lower() or 'details' in x.lower()) if x else False
            )
            description = desc_elem.get_text(strip=True) if desc_elem else ""
            
            # Determine update type
            text_lower = item.get_text().lower()
            if 'announcement' in text_lower:
                update_type = 'announcement'
            elif 'grade' in text_lower or 'score' in text_lower:
                update_type = 'grade'
            elif 'assignment' in text_lower or 'due' in text_lower:
                update_type = 'assignment'
            else:
                update_type = 'content'
            
            # Extract due date
            due_date = None
            due_elem = item.find(string=lambda x: x and 'due' in x.lower() if x else False)
            if due_elem:
                due_date = due_elem.strip()
            
            # Extract URL
            url = None
            link_elem = item.find('a', href=True)
            if link_elem:
                url = link_elem.get('href')
                if url and not url.startswith('http'):
                    url = f"{self.blackboard_url}{url}"
            
            return CourseUpdate(
                course_id=course_id,
                course_name=course_name,
                update_type=update_type,
                title=title,
                description=description,
                timestamp=datetime.now().isoformat(),
                url=url,
                due_date=due_date
            )
            
        except Exception as e:
            logger.error(f"Error parsing activity item: {e}")
            return None