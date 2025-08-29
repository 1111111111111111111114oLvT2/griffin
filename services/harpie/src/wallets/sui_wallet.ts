import { SuiWallet as OKXSuiWallet } from '@okxweb3/coin-sui';
import { WalletTypes } from '../interfaces/WalletInterfaces';

export class SuiWallet {
  private wallet: OKXSuiWallet;

  constructor() {
    this.wallet = new OKXSuiWallet();
  }

  async getRandomPrivateKey(): Promise<string> {
    return this.wallet.getRandomPrivateKey();
  }

  async getDerivedPrivateKey(params: {
    mnemonic: string;
    hdPath: string;
  }): Promise<string> {
    return this.wallet.getDerivedPrivateKey(params);
  }

  async getNewAddress(params: {
    privateKey: string;
  }): Promise<WalletTypes.Address> {
    const address = await this.wallet.getNewAddress(params);
    const isValid = await this.wallet.validAddress({ address });
    if (!isValid) throw new Error('Endereço SUI inválido: ' + address);

    return address;
  }

  async validAddress(params: { address: string }): Promise<boolean> {
    return this.wallet.validAddress(params);
  }

  async signTransaction(params: {
    privateKey: string;
    data: any;
  }): Promise<string> {
    return this.wallet.signTransaction(params);
  }

  async generateWallet(): Promise<{
    privateKey: string;
    publicKey: string;
    address: WalletTypes.Address;
  }> {
    const privateKey = await this.getRandomPrivateKey();
    const address = await this.getNewAddress({ privateKey });

    return {
      privateKey,
      publicKey: privateKey,
      address,
    };
  }
}
