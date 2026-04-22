from abc import ABC, abstractmethod
from models import StandardMessageObject

class BaseAdapter(ABC):
    """
    Abstract Base Class for all VRT_ Adapters.
    """
    
    def __init__(self, adapter_id: str, config: dict = None):
        self.adapter_id = adapter_id
        self.config = config or {}

    @abstractmethod
    def create_smo(self, raw_data: any, user_uid: str) -> StandardMessageObject:
        """
        Transforms raw adapter-specific data into a Standard Message Object (SMO).
        """
        pass
