import hashlib
from dataclasses import dataclass, asdict
from typing import Optional, Dict


@dataclass
class CourseUpdate:
    # represents an update/activity in a course
    course_id: str
    course_name: str
    update_type: str  # 'announcement', 'content', 'grade', 'assignment'
    title: str
    description: str
    timestamp: str
    url: Optional[str] = None
    due_date: Optional[str] = None
    notified: bool = False
    id: Optional[int] = None
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    def get_hash(self) -> str:
        # generate unique hash for this update
        content = f"{self.course_id}{self.update_type}{self.title}{self.description}"
        return hashlib.md5(content.encode()).hexdigest()