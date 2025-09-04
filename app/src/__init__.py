#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Griffin - Anonymous Trading System

This is a professional TUI application for running trading strategies, analyzing signals,
and monitoring wallet balances as part of the Griffin project.

This application allows you to:
- Monitor real-time trading signals
- Execute trades based on signals
- Track portfolio performance
- View detailed trading history

Usage:
    python -m griffin_tui.main [OPTIONS]

Options:
    --strategy, -s      Trading strategy to use (default: v1)
    --capital, -c       Initial capital to use (default: 1000.0)
    --period, -p        Time period for analysis (default: 365d)
    --wallet, -w        Wallet address to monitor
    --debug             Enable debug logging
"""

__version__ = "0.1.0"
__author__ = "Griffin Team"
