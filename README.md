## Overview

Griffin is a sophisticated trading system designed to enable anonymous, cross-chain trading through a secure, proxy-routed architecture. The system combines:

- **Multi-chain liquidity aggregation** via SimpleSwap API
- **Privacy-preserving execution** through Mullvad/Tor networks
- **Institutional-grade asset management** using OKX's Web3 SDK

<p align="center">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/Python-logo-notext.svg/1869px-Python-logo-notext.svg.png" height="80" alt="Python">
  <img src="https://github.com/user-attachments/assets/b71f1cd5-c9a7-4785-b7b5-435b920c46c0" height="80" alt="Ferris the Crab">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/4/4c/Typescript_logo_2020.svg/1200px-Typescript_logo_2020.svg.png" height="80" alt="TypeScript">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Tor-logo-2011-flat.svg/1200px-Tor-logo-2011-flat.svg.png" height="80" alt="Tor">
  <img src="https://external-content.duckduckgo.com/iu/?u=https%3A%2F%2Fmullvad.net%2Fpress%2FMullvadVPN_logo_Round_RGB_Color_positive.png&f=1&nofb=1&ipt=8eec67127fd9830111ff608bb3d923db7699dd468da174f3844eebb3f5e29b78" height="100" alt="Mullvad">
</p>

## Core Trading Pairs

| Role                | Assets                          |
|---------------------|---------------------------------|
| Profit Anchor       | USDT (Solana, TRC20)            |
| Volatile Targets    | SOL, SUI, DOT                   |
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
| griffin (Core System)                                  | Python     |
| griffin gateway (Privacy Layer - Tor, Mullvad VPN)     | Rust       |
| harpie (Wallet Interface/OKX wallet SKD)               | TypeScript |
| nami (Multi-chain liquidity aggregation - SimpleSwap)  | Python     |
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

## Development Team/Core Contributors

- [@0x2fycy3](https://github.com/denzylegacy)
  Responsibilities:
  - Core Architecture
  - Market analysis algorithms
  - SimpleSwap API integration
  - Anonymity layer & proxy configuration

- [@ry-diffusion](https://github.com/ry-diffusion)
  Responsibilities:
  - Core Architecture
  - Architecture Review
  - Anonymity layer & proxy configuration
  
- [@ggsantoss](https://github.com/ggsantoss)
  Responsibilities:
  - OKX Web3 Wallet SDK integration
  - Multi-chain wallet security

- [@Levi-de-Souza-Cavalcanti-Dev](https://github.com/Levi-de-Souza-Cavalcanti-Dev)
  Responsibilities:
  - Market Analysis Strategy Developer


  - Market Analysis consultant
---

**Disclaimer**: All trade decisions made by this system are made autonomously based on market conditions.
