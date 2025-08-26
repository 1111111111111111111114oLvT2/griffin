import {
  Connection,
  Keypair,
  LAMPORTS_PER_SOL,
  PublicKey,
  SystemProgram,
  Transaction,
} from '@solana/web3.js';
import bs58 from 'bs58';
import { SolanaWallet } from '../wallets/solana_wallet';
import { UsdtSolana } from '../wallets/usdt_wallet';
import { getAssociatedTokenAddress } from '@solana/spl-token';
import eConfig from '../configs/eConfig';
import { SolanaException } from '../exceptions/SolanaException';

export class SolanaService {
  public conn: InstanceType<typeof Connection>;
  public solWallet: SolanaWallet;
  public usdtWallet: UsdtSolana;

  constructor() {
    this.conn = new Connection(eConfig.env.rpc_url, eConfig.env.commitment);
    this.solWallet = new SolanaWallet();
    this.usdtWallet = new UsdtSolana();
  }

  public isValidSolanaAddress(address: string): boolean {
    try {
      new PublicKey(address);
      return true;
    } catch {
      return false;
    }
  }

  public getWalletFromPrivateKey(priv: string): {
    address: string;
    publicKey: InstanceType<typeof PublicKey>;
  } {
    try {
      const secretKey = bs58.decode(priv);
      const keypair = Keypair.fromSecretKey(secretKey);
      return {
        address: keypair.publicKey.toBase58(),
        publicKey: keypair.publicKey,
      };
    } catch (err: any) {
      throw new SolanaException(`Chave privada inválida: ${err.message}`);
    }
  }

  public async getSolBalance(
    address: InstanceType<typeof PublicKey>,
  ): Promise<number> {
    try {
      const lamports = await this.conn.getBalance(address);
      return lamports / LAMPORTS_PER_SOL;
    } catch (err: any) {
      throw new SolanaException(`Erro ao consultar saldo SOL: ${err.message}`);
    }
  }

  public async getUsdtBalance(
    walletAddress: InstanceType<typeof PublicKey>,
  ): Promise<number> {
    try {
      const ata = await getAssociatedTokenAddress(
        this.usdtWallet.mint,
        walletAddress,
      );

      const { value } = await this.conn.getTokenAccountBalance(ata);
      return value.uiAmount ?? 0;
    } catch (err: any) {
      if (
        err.message?.includes('TokenAccountNotFoundError') ||
        err.message?.includes('could not find account')
      ) {
        return 0;
      }
      throw new SolanaException(
        `Não foi possível consultar saldo USDT: ${err.message}`,
      );
    }
  }

  public async sendSol(
    privateKey: string,
    toAddress: string,
    amountSol: number,
  ): Promise<string> {
    try {
      const payer = Keypair.fromSecretKey(bs58.decode(privateKey));
      const toPub = new PublicKey(toAddress);

      const balance = await this.getSolBalance(payer.publicKey);
      const estimatedFee = 0.000005;

      if (balance < amountSol + estimatedFee) {
        throw new SolanaException(
          `Saldo insuficiente. Disponível: ${balance} SOL, Solicitado: ${amountSol} SOL + taxa estimada: ${estimatedFee} SOL`,
        );
      }

      const { blockhash } = await this.conn.getLatestBlockhash(
        eConfig.env.commitment,
      );

      const tx = new Transaction({
        recentBlockhash: blockhash,
        feePayer: payer.publicKey,
      }).add(
        SystemProgram.transfer({
          fromPubkey: payer.publicKey,
          toPubkey: toPub,
          lamports: amountSol * LAMPORTS_PER_SOL,
        }),
      );

      tx.sign(payer);

      const txid = await this.conn.sendRawTransaction(tx.serialize(), {
        preflightCommitment: eConfig.env.commitment,
      });

      await this.conn.confirmTransaction(txid, eConfig.env.commitment);
      return txid;
    } catch (err: any) {
      throw new SolanaException(`Falha ao enviar SOL: ${err.message}`);
    }
  }

  public async sendUsdt(
    privateKey: string,
    fromAddress: string,
    toAddress: string,
    amountUsdt: number,
  ): Promise<string> {
    if (!this.isValidSolanaAddress(fromAddress)) {
      throw new SolanaException(
        `Endereço de origem inválido: ${fromAddress}. Certifique-se de usar um endereço Solana válido.`,
      );
    }
    if (!this.isValidSolanaAddress(toAddress)) {
      throw new SolanaException(
        `Endereço de destino inválido: ${toAddress}. Certifique-se de usar um endereço Solana válido (não Bitcoin).`,
      );
    }

    try {
      const fromPubKey = new PublicKey(fromAddress);
      const solBalance = await this.getSolBalance(fromPubKey);
      const minimumSolForTx = 0.002;

      if (solBalance < minimumSolForTx) {
        throw new SolanaException(
          `SOL insuficiente para taxas. Necessário pelo menos ${minimumSolForTx} SOL, disponível: ${solBalance} SOL`,
        );
      }

      const { blockhash } = await this.conn.getLatestBlockhash(
        eConfig.env.commitment,
      );

      const signedTx = await this.usdtWallet.transfer({
        privateKey,
        payer: fromAddress,
        from: fromAddress,
        to: toAddress,
        amount: amountUsdt,
        blockHash: blockhash,
        computeUnitLimit: 200000,
        computeUnitPrice: 15,
      });

      const txBytes = bs58.decode(signedTx);

      const txid = await this.conn.sendRawTransaction(txBytes, {
        preflightCommitment: eConfig.env.commitment,
        skipPreflight: false,
        maxRetries: 3,
      });

      await this.conn.confirmTransaction(txid, eConfig.env.commitment);
      return txid;
    } catch (err: any) {
      throw new SolanaException(`Falha ao enviar USDT: ${err.message}`);
    }
  }

  public async getWalletPublicAddress(privateKey: string): Promise<string> {
    try {
      return await this.solWallet.getPublicAddress(privateKey);
    } catch (err: any) {
      throw new SolanaException(
        `Não foi possível obter endereço público: ${err.message}`,
      );
    }
  }
}
