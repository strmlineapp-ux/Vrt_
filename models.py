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
    content: Any  # Supports Dict for simple text or List[Dict] for multimodal (text/image)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp_utc: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self):
        # Ensure content is not empty
        if not self.content:
            raise ValueError("Content cannot be empty.")
