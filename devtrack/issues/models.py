from abc import ABC, abstractmethod
from datetime import datetime


class BaseEntity(ABC):
    """Abstract base class for domain entities with validation and serialization."""

    @abstractmethod
    def validate(self):
        """Validate entity fields and raise ValueError on invalid data."""
        pass

    def to_dict(self):
        """Return a dictionary representation of the entity's attributes."""
        return {
            key: value
            for key, value in self.__dict__.items()
        }


class Reporter(BaseEntity):
    """Represents an engineer who files issues."""

    def __init__(self, id, name, email, team):
        self.id = id
        self.name = name
        self.email = email
        self.team = team

    def validate(self):
        if not isinstance(self.id, int) or isinstance(self.id, bool) or self.id <= 0:
            raise ValueError('ID must be a positive integer')
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError('Name cannot be empty')
        if not isinstance(self.email, str) or '@' not in self.email:
            raise ValueError('Invalid email')
        if not isinstance(self.team, str) or not self.team.strip():
            raise ValueError('Team cannot be empty')


class Issue(BaseEntity):
    """Represents a bug report or engineering task filed by a Reporter."""

    ALLOWED_STATUSES = ('open', 'in_progress', 'resolved', 'closed')
    ALLOWED_PRIORITIES = ('low', 'medium', 'high', 'critical')

    def __init__(self, id, title, description, status, priority, reporter_id, created_at=None):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id
        self.created_at = created_at if created_at is not None else str(datetime.now())

    def validate(self):
        if not isinstance(self.id, int) or isinstance(self.id, bool) or self.id <= 0:
            raise ValueError('ID must be a positive integer')
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError('Title cannot be empty')
        if self.status not in self.ALLOWED_STATUSES:
            raise ValueError(
                f"Invalid status '{self.status}'. Must be one of: {', '.join(self.ALLOWED_STATUSES)}"
            )
        if self.priority not in self.ALLOWED_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{self.priority}'. Must be one of: {', '.join(self.ALLOWED_PRIORITIES)}"
            )
        if (
            not isinstance(self.reporter_id, int)
            or isinstance(self.reporter_id, bool)
            or self.reporter_id <= 0
        ):
            raise ValueError('reporter_id must be a positive integer')

    def describe(self):
        """Return a priority-aware summary message for the issue."""
        return f"{self.title} [{self.priority}]"


class CriticalIssue(Issue):
    """High-urgency issue that overrides describe() with an urgent banner."""

    def describe(self):
        return f"[URGENT] {self.title} — needs immediate attention"


class LowPriorityIssue(Issue):
    """Low-urgency issue that overrides describe() with deferred guidance."""

    def describe(self):
        return f"{self.title} — low priority, handle when free"
