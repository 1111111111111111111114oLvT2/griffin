#!/usr/bin/env python3
import os, sys, json, django, time, requests, argparse
from decimal import Decimal, getcontext
from django.core.exceptions import ObjectDoesNotExist

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'griffin.settings')
django.setup()

from griffin import setup_logger
from operation.models import Operation
from daemon.engine import OperationEngine

logger = setup_logger(__name__)

def main():
    parser = argparse.ArgumentParser(description='Griffin Daemon - Run operations')
    parser.add_argument('operation', type=str, help='Name of the operation to run')
    parser.add_argument('--interval', '-i', type=int, default=300,
                        help='Interval between operation executions in seconds (default: 300)')

    args = parser.parse_args()

    logger.info("Daemon started")

    try:
        try:
            operation = Operation.objects.get(name=args.operation)
        except ObjectDoesNotExist:
            logger.error(f"Operation '{args.operation}' does not exist")
            available_operations = Operation.objects.all().values_list('name', flat=True)
            if available_operations:
                logger.info(f"Available operations: {', '.join(available_operations)}")
            else:
                logger.info("No operations found in the database")
            sys.exit(1)

        engine = OperationEngine(operation, interval=args.interval)

        logger.info(f"Running operation '{operation.name}' with interval of {args.interval} seconds")
        logger.info(f"Press Ctrl+C to stop the daemon")

        try:
            while True:
                engine.execute()
                logger.info(f"Sleeping for {engine.interval} seconds...")
                time.sleep(engine.interval)
        except KeyboardInterrupt:
            logger.info("Daemon stopped")
    except Exception as e:
        logger.exception(f"Error running daemon: {e}")
        sys.exit(1)
