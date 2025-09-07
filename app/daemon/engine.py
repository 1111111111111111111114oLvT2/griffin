import sys
import os
import django

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'griffin.settings')
django.setup()

import time
from griffin import setup_logger
from operation.models import Operation

logger = setup_logger(__name__)


class OperationEngine:
    def __init__(
        self,
        operation: Operation,
        interval: int = 300
    ) -> None:
        self.operation = operation
        self.interval = interval

    def execute(self) -> None:
        logger.info("Executing operation: %s", self.operation.name)


if __name__ == '__main__':
    logger.info("Daemon started")

    operation = Operation.objects.get(name="genesis")
    engine = OperationEngine(operation)
    try:
        while True:
            engine.execute()
            time.sleep(engine.interval)
    except KeyboardInterrupt:
        logger.info("Daemon stopped")
