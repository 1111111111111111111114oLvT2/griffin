<div align="center">

# Griffin

[Overview](#overview) • [Install](#installation) • [Configuration](#configuration) • [Running](#running-the-project) • [Contribute](#core-contributors)

![License](https://img.shields.io/github/license/0x2fycy3/griffin?style=flat-square&color=58839b)
![Last commit](https://img.shields.io/github/last-commit/0x2fycy3/griffin?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-gateway-CE412B?style=flat-square&logo=rust&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-harpie-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white)

*A privacy-preserving swing trading system that autonomously bridges volatile assets to USDT (Solana) through decentralized infrastructure.*

</div>

---

### Table of Contents
- [Overview](#overview)
- [Core Trading Pairs](#core-trading-pairs)
- [Key Features](#key-features)
- [Components & Stack](#components--stack)
- [Configuration](#configuration)
- [Installation](#installation)
- [Running the Project](#running-the-project)
- [Core Contributors](#core-contributors)

## Overview

Griffin is a sophisticated trading system designed to enable anonymous, cross-chain trading through a secure, proxy-routed architecture. The system combines:

- **Multi-chain liquidity aggregation** via SimpleSwap API
- **Privacy-preserving execution** through Mullvad/Tor networks
- **Institutional-grade asset management** using OKX's Web3 SDK

## Core Trading Pairs

| Role                | Assets                          |
|---------------------|---------------------------------|
| Profit Anchor       | USDT (Solana, TRC20)            |
| Volatile Targets    | SOL, SUI, DOT, etc...           |
| Value Reserve       | Bitcoin (On-chain settlement)   |

## Key Features

- **Abstraction Layer**: Unified blockchain access via [OKX Web3 SDK](https://okx.github.io/js-wallet-sdk/)
- **Liquidity Routing**: Optimized swaps through [SimpleSwap API](https://api.simpleswap.io/)
- **Stealth Execution**:
  - Tor bridges (obfs4/meek)
  - Mullvad SOCKS5 proxy support
- **Market Intelligence**:
  - Python-based volatility analysis
  - Multi-exchange price aggregation

## Components & Stack

| Component        | Technology |
|------------------|------------|
| web app (Django Operational Settings App)              | Python     |
| daemon (Core Process)                                  | Python     |
| griffin gateway (Privacy Layer - Tor, Mullvad VPN)     | Rust       |
| harpie (Wallet Interface/OKX wallet SKD)               | TypeScript |
| seyeon (Market Analysis)                               | Python     |

## Simplified System Workflow Example

```mermaid
graph LR
    A[Market Analysis] --> B{Trading Signal}
    B -->|Buy| C[USDT→Volatile]
    B -->|Sell| D[Volatile→USDT]
    B -->|Hodl| E[Wait]
    C & D --> F[OKX SDK Execution]
    F --> G[Mullvad/Tor Routing]
```

## Configuration

### Privacy Setup

Choose either Tor or Mullvad proxy:

```yaml
privacy:
  method: mullvad # or 'tor'
  mullvad:
    socks5_host: 10.8.0.1
    socks5_port: 1080
  tor_bridges:
    - obfs4
    - meek
```

### Wallet Configuration

To be written

## API Integrations

- [SimpleSwap API Documentation](https://api.simpleswap.io/)
- [OKX Web3 Wallet SDK](https://okx.github.io/js-wallet-sdk/)
- [Mullvad Proxy Setup](https://mullvad.net/en/help/socks5-proxy)
- [Tor Bridges](https://bridges.torproject.org/)

## Installation

```bash
# Clone repository (private)
git clone git@github.com:0x2fycy3/griffin.git

# Build core components
cd griffin/core
cargo build --release

# Install dependencies
npm install  # for wallet interface
pip install -r requirements.txt  # for analysis engine
```

## Running the Project

Griffin consists of multiple services that work together. We've included shell scripts to easily start and stop all components.

### Starting All Services

```bash
# Make the script executable (first time only)
chmod +x run_griffin.sh

# Run all Griffin services
./run_griffin.sh
```

This will start:
- Griffin Gateway (Rust) with proper logging http://127.0.0.1:3000
- Harpie Service (Node.js) on http://127.0.0.1:8081
- Django Application http://127.0.0.1:8000
- Main Daemon with the Python virtual environment

Each service will run in its own terminal window, and logs will be saved to the `logs` directory for troubleshooting.

### Stopping All Services

```bash
# Make the script executable (first time only)
chmod +x stop_griffin.sh

# Stop all Griffin services
./stop_griffin.sh
```

The stop script will gracefully terminate all running Griffin services, including those running on specific ports and background processes. It will also attempt to close any terminal windows opened by the start script if you have wmctrl or xdotool installed (`sudo apt install wmctrl` or `sudo apt install xdotool`).

## Core Contributors

| Contributor | Contribution |
|---|---|
| [@0x2fycy3](https://github.com/0x2fycy3) | Lead Architecture & Strategy — market analysis algorithms, SimpleSwap API integration, anonymity layer & proxy implementation |
| [@ry-diffusion](https://github.com/ry-diffusion) | System Architecture & Review — core infrastructure design, anonymity layer & proxy implementation |
| [@ggsantoss](https://github.com/ggsantoss) | OKX Web3 Wallet SDK integration, multi-chain wallet security |
| [@Levi-de-Souza-Cavalcanti-Dev](https://github.com/Levi-de-Souza-Cavalcanti-Dev) | Market Analysis Strategy Developer |

---

**Disclaimer**: All trade decisions made by this system are made autonomously based on market conditions.
