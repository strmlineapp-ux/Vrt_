from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from datetime import datetime

@dataclass
class StandardMessageObject:
    """
    Standard Message Object (SMO) v2.0
    Used for normalizing messages across different adapters.
    """
    adapter_id: str
    user_uid: str
    content: Dict[str, Any]  # Expected keys: 'text', 'type'
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp_utc: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self):
        if 'text' not in self.content or 'type' not in self.content:
            raise ValueError("Content must contain 'text' and 'type' keys.")
