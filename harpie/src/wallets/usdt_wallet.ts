import { SolWallet } from '@okxweb3/coin-solana';
import { PublicKey, Connection, Transaction, Keypair } from '@solana/web3.js';
import {
  getAssociatedTokenAddress,
  createAssociatedTokenAccountInstruction,
  getAccount,
} from '@solana/spl-token';
import bs58 from 'bs58';
import eConfig from '../configs/eConfig';
import { WalletException } from '../exceptions/WalletException';
import { SolanaException } from '../exceptions/SolanaException';

export class UsdtSolana {
  private wallet = new SolWallet();
  private connection: InstanceType<typeof Connection> = new Connection(
    eConfig.env.rpc_url,
    eConfig.env.commitment,
  );

  /** USDT SPL Token Mainnet */
  public mint = new PublicKey('Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB');

  private decimals = 6;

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
      const fromPubKey = new PublicKey(params.from);
      const toPubKey = new PublicKey(params.to);
      const payerKeypair = Keypair.fromSecretKey(
        bs58.decode(params.privateKey),
      );

      const ataRecipient = await getAssociatedTokenAddress(this.mint, toPubKey);

      let needsATA = false;
      try {
        await getAccount(this.connection, ataRecipient);
        console.log('✅ ATA do destinatário já existe');
      } catch {
        console.log('⚠️  ATA do destinatário não existe, será criado');
        needsATA = true;
      }

      const amountRaw = Math.floor(params.amount * Math.pow(10, this.decimals));

      if (needsATA) {
        const createAtaTx = new Transaction({
          recentBlockhash: params.blockHash,
          feePayer: payerKeypair.publicKey,
        }).add(
          createAssociatedTokenAccountInstruction(
            payerKeypair.publicKey, // payer
            ataRecipient, // ata
            toPubKey, // owner
            this.mint, // mint
          ),
        );

        createAtaTx.sign(payerKeypair);
        const createAtaTxId = await this.connection.sendRawTransaction(
          createAtaTx.serialize(),
          { preflightCommitment: eConfig.env.commitment },
        );
        await this.connection.confirmTransaction(
          createAtaTxId,
          eConfig.env.commitment,
        );
        console.log('✅ ATA criado:', createAtaTxId);
      }

      const txData = {
        type: 'tokenTransfer' as const,
        payer: params.payer,
        blockHash: params.blockHash,
        from: params.from,
        to: ataRecipient.toBase58(),
        amount: amountRaw.toString(),
        mint: this.mint.toBase58(),
        createAssociatedAddress: false,
        token2022: false,
        decimal: this.decimals,
        computeUnitLimit: params.computeUnitLimit ?? 140_000,
        computeUnitPrice: params.computeUnitPrice ?? 10,
      };

      console.log('📤 Enviando transferência USDT:', {
        from: params.from,
        to: params.to,
        ataRecipient: ataRecipient.toBase58(),
        amount: params.amount,
        amountRaw: amountRaw,
      });

      const signedTx = await this.wallet.signTransaction({
        privateKey: params.privateKey,
        data: txData,
      });

      return signedTx;
    } catch (err: any) {
      console.error('❌ Erro detalhado na transferência USDT:', err);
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
