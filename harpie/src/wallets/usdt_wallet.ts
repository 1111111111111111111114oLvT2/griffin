import { SolWallet } from '@okxweb3/coin-solana';
import { PublicKey, Connection, Transaction, Keypair } from '@solana/web3.js';
import {
  getAssociatedTokenAddress,
  createAssociatedTokenAccountInstruction,
  getAccount,
  createTransferInstruction,
  TOKEN_PROGRAM_ID,
} from '@solana/spl-token';
import bs58 from 'bs58';
import eConfig from '../configs/eConfig';
import { WalletException } from '../exceptions/WalletException';
import { SolanaException } from '../exceptions/SolanaException';
import { Commitment } from '@solana/web3.js';

export class UsdtSolana {
  private wallet = new SolWallet();
  private connection: InstanceType<typeof Connection> = new Connection(
    eConfig.env.rpc_url,
    {
      commitment: eConfig.env.commitment,
      confirmTransactionInitialTimeout: 25000,
    },
  );

  /** USDT SPL Token Mainnet */
  public mint = new PublicKey('Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB');

  public decimals = 6;

  private async checkATAExists(
    ata: InstanceType<typeof PublicKey>,
  ): Promise<boolean> {
    try {
      await getAccount(this.connection, ata);
      return true;
    } catch (error: any) {
      if (error.name === 'TokenAccountNotFoundError') {
        return false;
      }
      return false;
    }
  }

  public async transfer(params: {
    privateKey: string;
    payer: string;
    from: string;
    to: string;
    amount: number;
    blockHash: string;
    computeUnitLimit?: number;
    computeUnitPrice?: number;
  }): Promise<string> {
    try {
      console.log('🚀 Iniciando transferência USDT...');
      console.log('From:', params.from);
      console.log('To:', params.to);
      console.log('Amount:', params.amount);

      const fromPubKey = new PublicKey(params.from);
      const toPubKey = new PublicKey(params.to);
      const payerKeypair = Keypair.fromSecretKey(
        bs58.decode(params.privateKey),
      );

      const sourceAta = await getAssociatedTokenAddress(this.mint, fromPubKey);
      const destinationAta = await getAssociatedTokenAddress(
        this.mint,
        toPubKey,
      );

      console.log('Source ATA:', sourceAta.toBase58());
      console.log('Destination ATA:', destinationAta.toBase58());

      const sourceAtaExists = await this.checkATAExists(sourceAta);
      const destinationAtaExists = await this.checkATAExists(destinationAta);

      console.log('Source ATA exists:', sourceAtaExists);
      console.log('Destination ATA exists:', destinationAtaExists);

      if (!sourceAtaExists) {
        throw new SolanaException(
          `Conta de token USDT não existe para o endereço de origem: ${params.from}`,
        );
      }

      try {
        const sourceAccount = await getAccount(this.connection, sourceAta);
        const currentBalance =
          Number(sourceAccount.amount) / Math.pow(10, this.decimals);
        console.log('Saldo atual:', currentBalance, 'USDT');

        if (currentBalance < params.amount) {
          throw new SolanaException(
            `Saldo insuficiente. Disponível: ${currentBalance} USDT, Solicitado: ${params.amount} USDT`,
          );
        }
      } catch (error: any) {
        throw new SolanaException(
          `Erro ao verificar saldo da conta de origem: ${error.message}`,
        );
      }

      const amountRaw = Math.floor(params.amount * Math.pow(10, this.decimals));
      console.log('🔢 Amount raw:', amountRaw);

      const transaction = new Transaction({
        recentBlockhash: params.blockHash,
        feePayer: payerKeypair.publicKey,
      });

      if (!destinationAtaExists) {
        console.log('📝 Criando instrução para ATA de destino...');
        const createATAInstruction = createAssociatedTokenAccountInstruction(
          payerKeypair.publicKey, // payer
          destinationAta, // ata
          toPubKey, // owner
          this.mint,
        );
        transaction.add(createATAInstruction);
      }

      console.log('Criando instrução de transferência...');
      const transferInstruction = createTransferInstruction(
        sourceAta, // source
        destinationAta, // destination
        fromPubKey, // owner
        amountRaw, // amount
        [], // multiSigners
        TOKEN_PROGRAM_ID, // programId
      );

      transaction.add(transferInstruction);

      console.log('Assinando transação...');
      transaction.sign(payerKeypair);

      const serializedTx = transaction.serialize();
      const signedTxBase58 = bs58.encode(serializedTx);

      console.log('Transação criada e assinada com sucesso');
      return signedTxBase58;
    } catch (err: any) {
      console.error('Erro detalhado na transferência USDT:', err);
      if (err instanceof WalletException || err instanceof SolanaException)
        throw err;
      throw new SolanaException(
        'Erro ao transferir USDT: ' + (err?.message ?? JSON.stringify(err)),
      );
    }
  }

  public async validateSignature(signedTx: string): Promise<boolean> {
    try {
      return this.wallet.validSignedTransaction({ tx: signedTx });
    } catch (err: any) {
      throw new SolanaException(
        'Erro ao validar assinatura: ' + (err?.message ?? JSON.stringify(err)),
      );
    }
  }
}
