#!/usr/bin/env python3
import os, sys, json, django, time, requests, argparse
from decimal import Decimal, getcontext
from django.core.exceptions import ObjectDoesNotExist

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "griffin.settings")
django.setup()

from griffin.logger import setup_logger
from operation.models import Operation
from daemon.engine import OperationEngine

logger = setup_logger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Griffin Daemon - Run operations")
    parser.add_argument(
        "operation", type=str, nargs="?", help="Name of the operation to run (optional)"
    )
    parser.add_argument(
        "--interval",
        "-i",
        type=int,
        default=300,
        help="Interval between operation executions in seconds (default: 300)",
    )

    args = parser.parse_args()

    logger.info("Daemon started")

    try:
        if args.operation:
            try:
                operation = Operation.objects.get(name=args.operation)
                operations = [operation]
                logger.info(
                    f"Running operation '{operation.name}' with interval of {args.interval} seconds"
                )
            except ObjectDoesNotExist:
                logger.error(f"Operation '{args.operation}' does not exist")
                available_operations = Operation.objects.all().values_list(
                    "name", flat=True
                )
                if available_operations:
                    logger.info(
                        f"Available operations: {', '.join(available_operations)}"
                    )
                else:
                    logger.info("No operations found in the database")
                sys.exit(1)
        else:
            operations = Operation.objects.all()
            if not operations:
                logger.error("No operations found in the database")
                sys.exit(1)
            logger.info(
                f"Running all available operations ({operations.count()}) with interval of {args.interval} seconds"
            )

        logger.info(f"Press Ctrl+C to stop the daemon")

        try:
            while True:
                for operation in operations:
                    try:
                        engine = OperationEngine(
                            operation=operation, interval=args.interval
                        )
                        engine.execute()
                    except Exception as e:
                        logger.error(
                            f"Error executing operation '{operation.name}': {e}"
                        )

                logger.info(f"Sleeping for {args.interval} seconds...")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            logger.info("Daemon stopped")
    except Exception as e:
        logger.exception(f"Error running daemon: {e}")
        sys.exit(1)
