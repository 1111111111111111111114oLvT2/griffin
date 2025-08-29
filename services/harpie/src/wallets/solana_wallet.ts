import { SolWallet } from '@okxweb3/coin-solana';
import { Keypair } from '@solana/web3.js';
import bs58 from 'bs58';

export class SolanaWallet {
  private wallet = new SolWallet();

  async getRandomPrivateKey(): Promise<string> {
    return this.wallet.getRandomPrivateKey();
  }

  async getPublicAddress(privateKey: string): Promise<string> {
    const address = await this.wallet.getNewAddress({ privateKey });
    const isValid = await this.wallet.validAddress({ address });
    if (!isValid) throw new Error('Endereço inválido: ' + address);
    return address;
  }

  async generateWallet(): Promise<{
    privateKey: string;
    publicKey: string;
    address: string;
  }> {
    const keypair = Keypair.generate();
    return {
      privateKey: bs58.encode(keypair.secretKey),
      publicKey: keypair.publicKey.toBase58(),
      address: keypair.publicKey.toBase58(),
    };
  }
}
