#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import argparse
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

# from src.core import GriffinApp
from src.settings import setup_logger

logger = setup_logger(__name__)


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Griffin TUI - Anonymous Trading System",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )

    parser.add_argument(
        "--strategy", "-s",
        type=str,
        default="v1",
        help="Trading strategy to use (e.g., v1, v2)"
    )

    parser.add_argument(
        "--capital", "-c",
        type=float,
        default=1000.0,
        help="Initial capital to use for trading"
    )

    parser.add_argument(
        "--period", "-p",
        type=str,
        default="365d",
        help="Time period for analysis (e.g., 30d, 90d, 365d)"
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )

    parser.add_argument(
        "--info",
        action="store_true",
        help="Display information about the application and exit"
    )

    # parser.add_argument(
    #     "--non-interactive", "-n",
    #     action="store_true",
    #     help="Run in non-interactive mode (for automated runs or small terminals)"
    # )

    return parser.parse_args()


def print_info():
    """Print information about the application."""
    print("\nGriffin TUI - Trading Strategy Runner")
    print("====================================\n")
    print("This application allows you to:")
    print("- Monitor real-time trading signals")
    print("- Execute trades based on signals")
    print("- Track portfolio performance")
    print("- View detailed trading history\n")
    print("Terminal Requirements:")
    print("- The terminal should support colors for best experience")
    print("- Minimum terminal size: 80x24 characters")
    print("- For best experience, use a terminal size of at least 120x30\n")
    print("Navigation:")
    print("- q: Quit the application")
    print("- Arrow Up/Down: Navigate through trade history")
    print("- r: Refresh data")
    print("- b: Toggle backtest simulation view")
    print("- s: Start/Pause simulation")
    # print("Non-interactive mode:")
    # print("Use --non-interactive or -n to run the simulation in text-only mode\n")
    # print("For more options, use --help\n")

def main():
    """Main entry point for the Griffin TUI application."""
    try:
        args = parse_arguments()

        if args.info:
            print_info()
            return

        logger.info("Starting Griffin TUI application")
        logger.debug(f"Arguments: {args}")

        # app = GriffinApp(args)
        # app.run()

    except KeyboardInterrupt:
        logger.info("Application terminated by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unhandled error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
