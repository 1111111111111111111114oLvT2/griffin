import axios from 'axios';
import { SuiWallet } from '../wallets/sui_wallet';
import { SuiException } from '../exceptions/SuiException';
import eConfig from '../configs/eConfig';
import { publicKey } from '@okxweb3/coin-solana/dist/sdk/buffer-layout';
import { WalletTypes } from '../interfaces/WalletInterfaces';

interface SuiCoin {
  coinType: string;
  coinObjectId: string;
  version: string;
  digest: string;
  balance: string;
  previousTransaction: string;
}

interface SuiBalance {
  coinType: string;
  coinObjectCount: number;
  totalBalance: string;
  lockedBalance: {
    epochId: number;
    number: string;
  }[];
}

interface WalletAddress {
  address: string;
  publicKey: string;
}

export class SuiService {
  public suiWallet: SuiWallet;
  private rpcUrl: string;

  constructor() {
    this.suiWallet = new SuiWallet();
    this.rpcUrl = eConfig.env.sui_rpc_url;
  }

  public isValidSuiAddress(address: string): boolean {
    return /^0x[a-fA-F0-9]{64}$/.test(address);
  }

  /** Converte SUI ↔ MIST */
  public suiToMist(sui: number): string {
    return Math.floor(sui * 1_000_000_000).toString();
  }
  public mistToSui(mist: string): number {
    return parseInt(mist) / 1_000_000_000;
  }

  private async rpcCall(method: string, params: any[] = []): Promise<any> {
    const response = await axios.post(
      this.rpcUrl,
      {
        jsonrpc: '2.0',
        id: 1,
        method,
        params,
      },
      {
        headers: { 'Content-Type': 'application/json' },
      },
    );

    if (response.data.error) {
      throw new SuiException(`RPC Error: ${response.data.error.message}`);
    }
    return response.data.result;
  }

  public async getWalletFromPrivateKey(
    privateKey: string,
  ): Promise<WalletTypes.Address> {
    const address: WalletTypes.Address = await this.suiWallet.getNewAddress({
      privateKey,
    });
    return address;
  }

  public async getWalletPublicAddress(
    privateKey: string,
  ): Promise<WalletTypes.Address> {
    const address = await this.getWalletFromPrivateKey(privateKey);
    return address;
  }

  public async getSuiBalance(address: string): Promise<number> {
    const derived_adress = await this.getWalletFromPrivateKey(address);

    const balances = await this.rpcCall('suix_getAllBalances', [
      derived_adress.address,
    ]);
    const suiBalance = balances.find(
      (b: SuiBalance) => b.coinType === '0x2::sui::SUI',
    );
    return suiBalance ? this.mistToSui(suiBalance.totalBalance) : 0;
  }

  public async getTokenBalance(
    address: string,
    coinType: string,
  ): Promise<number> {
    const balance = await this.rpcCall('suix_getBalance', [address, coinType]);
    return this.mistToSui(balance.totalBalance);
  }

  public async getAllCoins(address: string): Promise<SuiCoin[]> {
    const result = await this.rpcCall('suix_getAllCoins', [
      address,
      null,
      null,
    ]);
    return result.data || [];
  }

  public async getTransaction(txHash: string): Promise<any> {
    return await this.rpcCall('sui_getTransactionBlock', [
      txHash,
      {
        showInput: true,
        showEffects: true,
        showEvents: true,
        showObjectChanges: true,
      },
    ]);
  }

  public async sendSui(
    privateKey: string,
    toAddress: string,
    amountSui: number,
  ): Promise<string> {
    const { address: fromAddress } =
      await this.getWalletFromPrivateKey(privateKey);
    const coins = await this.rpcCall('suix_getCoins', [
      fromAddress,
      '0x2::sui::SUI',
      null,
      null,
    ]);
    if (!coins.data?.length)
      throw new SuiException('Nenhuma moeda SUI encontrada');

    const txData = {
      type: 'transfer',
      sender: fromAddress,
      recipient: toAddress,
      amount: this.suiToMist(amountSui),
      coinType: '0x2::sui::SUI',
      coins: coins.data.slice(0, 10),
      gasPayment: coins.data[0].coinObjectId,
      gasBudget: '10000000',
    };

    const signedTx = await this.suiWallet.signTransaction({
      privateKey,
      data: txData,
    });
    const result = await this.rpcCall('sui_executeTransactionBlock', [
      signedTx,
      { showEffects: true },
    ]);
    return result.digest;
  }

  public async sendToken(
    privateKey: string,
    toAddress: string,
    amount: number,
    coinType: string,
    decimals: number = 9,
  ): Promise<string> {
    const { address: fromAddress } =
      await this.getWalletFromPrivateKey(privateKey);
    const coins = await this.rpcCall('suix_getCoins', [
      fromAddress,
      coinType,
      null,
      null,
    ]);
    if (!coins.data?.length)
      throw new SuiException(`Nenhuma moeda ${coinType} encontrada`);

    const rawAmount = Math.floor(amount * Math.pow(10, decimals)).toString();

    const txData = {
      type: 'tokenTransfer',
      sender: fromAddress,
      recipient: toAddress,
      amount: rawAmount,
      coinType,
      coins: coins.data,
      gasBudget: '10000000',
    };

    const signedTx = await this.suiWallet.signTransaction({
      privateKey,
      data: txData,
    });
    const result = await this.rpcCall('sui_executeTransactionBlock', [
      signedTx,
      { showEffects: true },
    ]);
    return result.digest;
  }
}
