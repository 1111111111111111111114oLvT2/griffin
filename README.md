<div align="center">
  <h1>Griffin - anonymous multi-chain trading system</h1>

  [![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
  [![Rust](https://img.shields.io/badge/Rust-1.70%2B-orange.svg)](https://www.rust-lang.org/)
  [![Privacy](https://img.shields.io/badge/Privacy-Tor%2C%20Mullvad%20Proxy-success)](https://mullvad.net)
  [![Blockchain](https://img.shields.io/badge/Blockchain-Multi--Chain-informational)](https://okx.com/web3)

  A privacy-preserving swing trading system that autonomously bridges volatile assets to USDT(Sol) through decentralized infrastructure.
</div>

## Overview

Griffin is a sophisticated trading system designed to enable anonymous, cross-chain trading through a secure, proxy-routed architecture. The system combines:

- **Multi-chain liquidity aggregation** via SimpleSwap API
- **Privacy-preserving execution** through Mullvad/Tor networks
- **Institutional-grade asset management** using OKX's Web3 SDK

<p align="center">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/d/d5/Rust_programming_language_black_logo.svg/1024px-Rust_programming_language_black_logo.svg.png" height="80" alt="Rust">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/4/4c/Typescript_logo_2020.svg/1200px-Typescript_logo_2020.svg.png" height="80" alt="TypeScript">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/Python-logo-notext.svg/1869px-Python-logo-notext.svg.png" height="80" alt="Python">
  <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/1/15/Tor-logo-2011-flat.svg/1200px-Tor-logo-2011-flat.svg.png" height="80" alt="Tor">
  <img src="https://mullvad.net/media/uploads/2019/05/14/mullvad-vpn-logo.png" height="80" alt="Mullvad">
  <img src="https://cryptologos.cc/logos/solana-sol-logo.png" height="80" alt="Solana">
  <img src="https://cryptologos.cc/logos/sui-sui-logo.png" height="80" alt="SUI">
  <img src="https://cryptologos.cc/logos/polkadot-new-dot-logo.png" height="80" alt="Polkadot">
</p>

## Core Trading Pairs

| Role                | Assets                          |
|---------------------|---------------------------------|
| Profit Anchor       | USDT (Solana)                   |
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

## Technology Stack

| Component        | Technology |
|------------------|------------|
| Core System      | Rust       |
| Wallet Interface | TypeScript |
| Market Analysis  | Python     |
| Privacy Layer    | Tor, Mullvad VPN |
| Blockchain       | Solana, USDT (TRC20) |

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
git clone git@github.com:denzylegacy/griffin.git

# Build core components
cd griffin/core
cargo build --release

# Install dependencies
npm install  # for wallet interface
pip install -r requirements.txt  # for analysis engine
```

## Development Team/Core Contributors

- **[denzylegacy](https://github.com/denzylegacy)**
  *Responsibilities*:
  - Core Architecture (Rust system design)
  - Market analysis algorithms
  - SimpleSwap API integration
  - Anonymity layer & proxy configuration

- **[ggsantoss](https://github.com/ggsantoss)**
  *Responsibilities*:
  - OKX Web3 Wallet SDK integration
  - Multi-chain wallet security

- **William**
  *Responsibilities*:
  - Market Analysis Specialist

---

**Disclaimer**: All trade decisions made by this system are made autonomously based on market conditions.
