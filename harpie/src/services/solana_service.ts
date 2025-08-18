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
      console.log('SOL Address:', address.toBase58());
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

      console.log('USDT ATA:', ata.toBase58());

      const { value } = await this.conn.getTokenAccountBalance(ata);
      return value.uiAmount ?? 0;
    } catch (err: any) {
      if (
        err.message?.includes('TokenAccountNotFoundError') ||
        err.message?.includes('could not find account')
      ) {
        console.log('ATA não encontrada, saldo = 0');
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
      console.log('To:', toAddress);
      console.log('Amount:', amountSol);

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

      console.log('Aguardando confirmação...');
      await this.conn.confirmTransaction(txid, eConfig.env.commitment);

      console.log('SOL enviado com sucesso!');
      console.log('Explorer: https://solscan.io/tx/' + txid);

      return txid;
    } catch (err: any) {
      console.error('Erro ao enviar SOL:', err);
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
      console.log('From:', fromAddress);
      console.log('To:', toAddress);
      console.log('Amount:', amountUsdt, 'USDT');

      const fromPubKey = new PublicKey(fromAddress);
      const solBalance = await this.getSolBalance(fromPubKey);
      const minimumSolForTx = 0.002; // SOL mínimo para transação + criação de ATA se necessário

      if (solBalance < minimumSolForTx) {
        throw new SolanaException(
          `SOL insuficiente para taxas. Necessário pelo menos ${minimumSolForTx} SOL, disponível: ${solBalance} SOL`,
        );
      }

      const { blockhash } = await this.conn.getLatestBlockhash(
        eConfig.env.commitment,
      );
      console.log('Blockhash obtido:', blockhash);

      const signedTx = await this.usdtWallet.transfer({
        privateKey,
        payer: fromAddress,
        from: fromAddress,
        to: toAddress,
        amount: amountUsdt,
        blockHash: blockhash,
        computeUnitLimit: 200000, // aumentar limite para criação de ATA caso necessário
        computeUnitPrice: 15, // aumentar preço para prioridade
      });

      const txBytes = bs58.decode(signedTx);

      const txid = await this.conn.sendRawTransaction(txBytes, {
        preflightCommitment: eConfig.env.commitment,
        skipPreflight: false,
        maxRetries: 3,
      });

      console.log('Transaction ID:', txid);
      console.log('Aguardando confirmação...');

      await this.conn.confirmTransaction(txid, eConfig.env.commitment);

      console.log('USDT enviado com sucesso!');
      console.log('Explorer: https://solscan.io/tx/' + txid);

      return txid;
    } catch (err: any) {
      console.error('Erro detalhado no envio USDT:', err);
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
