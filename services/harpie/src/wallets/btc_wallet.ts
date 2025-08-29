import { BtcWallet as OKXBtcWallet } from '@okxweb3/coin-bitcoin';

export class BtcWallet {
  private wallet: OKXBtcWallet;

  constructor() {
    this.wallet = new OKXBtcWallet();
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

  async getNewAddress(params: { privateKey: string; addressType?: string }) {
    return this.wallet.getNewAddress(params);
  }

  async validAddress(params: { address: string }): Promise<boolean> {
    return this.wallet.validAddress(params);
  }

  async signTransaction(params: { privateKey: string; data: any }) {
    return this.wallet.signTransaction(params);
  }
}
