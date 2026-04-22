import logging
import datetime
import os

class VrtUnifiedLogger:
    """
    Unified Logger for the VRT_ Ecosystem.
    Records transaction metadata and safety outcomes without logging 
    the actual content of messages to ensure privacy and compliance.
    """
    
    def __init__(self, log_file: str = 'vrt_system.log'):
        self.log_file = log_file
        # Configure standard logging
        logging.basicConfig(
            filename=self.log_file,
            level=logging.INFO,
            format='%(message)s'
        )

    def log_transaction(self, agent: str, action: str, user_id: str):
        """
        Logs a transaction in the specified format:
        [TIMESTAMP] [AGENT] [ACTION] [USER_ID]
        """
        timestamp = datetime.datetime.utcnow().isoformat()
        log_entry = f"[{timestamp}] [AGENT: {agent}] [ACTION: {action}] [USER_ID: {user_id}]"
        
        # Log to file
        logging.info(log_entry)
        # Also print to console for real-time monitoring
        print(f"[LOG] {log_entry}")

# Singleton instance for system-wide use
vrt_logger = VrtUnifiedLogger()
