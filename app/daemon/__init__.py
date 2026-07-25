#!/usr/bin/env python3

import argparse
import os
import sys
import time

import django
from django.core.exceptions import ObjectDoesNotExist

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ = os.environ.setdefault("DJANGO_SETTINGS_MODULE", "griffin.settings")
django.setup()

from daemon.engine import OperationEngine  # noqa: E402
from griffin.logger import setup_logger  # noqa: E402
from operation.models import Operation  # noqa: E402

logger = setup_logger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Griffin Daemon - Run operations")
    _ = parser.add_argument(
        "operation", type=str, nargs="?", help="Name of the operation to run (optional)"
    )
    _ = parser.add_argument(
        "--interval",
        "-i",
        type=int,
        default=300,
        help="Interval between operation executions in seconds (default: 300)",
    )

    args = parser.parse_args()

    logger.info("Daemon started")

    try:
        operations = []

        if args.operation:
            try:
                operation = Operation.objects.get(name=args.operation, is_active=True)
                operations = [operation]
                logger.info(
                    f"Running operation '{operation.name}' with interval of {args.interval} seconds"
                )
            except ObjectDoesNotExist:
                logger.error(
                    f"Operation '{args.operation}' does not exist or is inactive"
                )
                available_operations = Operation.objects.filter(
                    is_active=True
                ).values_list("name", flat=True)
                if available_operations:
                    logger.info(
                        f"Available operations: {', '.join(available_operations)}"
                    )
                else:
                    logger.info("No active operations found in the database")
                logger.info(
                    "Daemon will exit since specific operation was requested but not found"
                )
                return
        else:
            operations = Operation.objects.filter(is_active=True)
            if operations.exists():
                logger.info(
                    f"Running all available operations ({operations.count()}) with interval of {args.interval} seconds"
                )
            else:
                logger.info(
                    "No active operations found in the database - daemon will check periodically for new operations"
                )

        logger.info(f"Daemon will check for operations every {args.interval} seconds")
        logger.info("Press Ctrl+C to stop the daemon")

        try:
            iteration = 0
            while True:
                iteration += 1
                logger.info(f"Starting daemon iteration #{iteration}")

                try:
                    if args.operation:
                        current_operations = operations
                    else:
                        current_operations = Operation.objects.filter(is_active=True)

                    operations_count = (
                        current_operations.count()
                        if hasattr(current_operations, "count")
                        else len(current_operations)
                    )

                    if operations_count > 0:
                        logger.info(f"Found {operations_count} operation(s) to execute")
                        for operation in current_operations:
                            try:
                                logger.info(f"Executing operation: {operation.name}")
                                engine = OperationEngine(
                                    operation=operation, interval=args.interval
                                )
                                engine.execute()
                                logger.info(
                                    f"Operation '{operation.name}' executed successfully"
                                )
                            except Exception as e:
                                logger.error(
                                    f"Error executing operation '{operation.name}': {e}",
                                    exc_info=True,
                                )
                    else:
                        logger.info(
                            "No active operations found - waiting for operations to be created..."
                        )

                except Exception as e:
                    logger.error(
                        f"Error during operation check/execution: {e}", exc_info=True
                    )

                logger.info(
                    f"Iteration #{iteration} complete. Sleeping for {args.interval} seconds..."
                )
                time.sleep(args.interval)

        except KeyboardInterrupt:
            logger.info("Received interrupt signal - stopping daemon gracefully")
        except Exception as e:
            logger.exception(f"Unexpected error in daemon main loop: {e}")
            raise

    except Exception as e:
        logger.exception(f"Critical error in daemon startup: {e}")
        sys.exit(1)

    logger.info("Daemon stopped")
