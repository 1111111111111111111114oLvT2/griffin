import { config as envConfig } from 'dotenv';
import dotenv from 'dotenv';
import { PublicKey } from '@solana/web3.js';

envConfig();

dotenv.config({ quiet: true });

interface EnvConfig {
  rpc_url: string;
  usdt_mint: InstanceType<typeof PublicKey>;
  usdt_decimals: number;
  commitment: 'processed' | 'confirmed' | 'finalized';
  sui_rpc_url: string;
}

const env: EnvConfig = {
  rpc_url:
    process.env.SOLANA_RPC_URL ||
    'https://api.mainnet-beta.solana.com' ||
    'https://solana.drpc.org/',
  usdt_mint: new PublicKey(
    process.env.USDT_MINT || 'Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB',
  ),
  usdt_decimals: parseInt(process.env.USDT_DECIMALS || '6', 10),
  commitment:
    (process.env.SOLANA_COMMITMENT as EnvConfig['commitment']) || 'confirmed',
  sui_rpc_url: process.env.SUI_RPC_URL || 'https://fullnode.mainnet.sui.io:443',
};

export default {
  env,
};
