import { Request, Response } from 'express';
import Joi from 'joi';
import { SolanaService } from '../../services/solana_service';
import { SolanaException } from '../../exceptions/SolanaException';
import { PublicKey } from '@solana/web3.js';
import { UniversalGateway } from '../../middleware/globalGetewayManager';
import { NetworkBlockedException } from '../../middleware/gatewayFetchInterceptor';

export class SolanaController {
  private static solService = new SolanaService();

  private static getBalanceSchema = Joi.object({
    privKey: Joi.string().required().messages({
      'any.required': 'É necessário informar uma chave privada Solana válida.',
      'string.empty': 'É necessário informar uma chave privada Solana válida.',
    }),
  });

  public static async getBalance(
    req: Request,
    res: Response,
  ): Promise<Response> {
    const { error } = this.getBalanceSchema.validate(req.query);

    if (error) {
      return res
        .status(400)
        .json({ success: false, error: error.details[0].message });
    }

    const { privKey } = req.query as { privKey: string };

    try {
      const wallet = this.solService.getWalletFromPrivateKey(privKey);
      const pubKey: InstanceType<typeof PublicKey> = wallet.publicKey;

      const solBalance = await this.solService.getSolBalance(pubKey);
      return res.json({
        success: true,
        address: pubKey.toBase58(),
        sol: solBalance,
      });
    } catch (err: any) {
      const message =
        err instanceof SolanaException
          ? err.message
          : 'Erro inesperado ao consultar saldo. ' + (err?.message || err);
      const status = err instanceof SolanaException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
    }
  }

  public static async createWallet(
    req: Request,
    res: Response,
  ): Promise<Response> {
    try {
      const wallet = await this.solService.solWallet.generateWallet();

      console.log(wallet);

      return res.json({
        success: true,
        message: 'Wallet criada com sucesso!',
        wallet: {
          privateKey: wallet.privateKey,
          publicKey: wallet.publicKey,
          address: wallet.address.toBase58(),
        },
      });
    } catch (err: any) {
      const message =
        err instanceof SolanaException
          ? err.message
          : 'Erro inesperado ao criar wallet. ' + (err?.message || err);
      return res.status(500).json({ success: false, error: message });
    }
  }

  private static sendSchema = Joi.object({
    privKey: Joi.string().required().messages({
      'any.required': 'Chave privada é obrigatória.',
      'string.empty': 'Chave privada é obrigatória.',
    }),
    toAddress: Joi.string().required().messages({
      'any.required': 'Endereço de destino é obrigatório.',
      'string.empty': 'Endereço de destino é obrigatório.',
    }),
    amount: Joi.number().positive().required().messages({
      'any.required': 'Valor de envio inválido.',
      'number.base': 'Valor de envio inválido.',
      'number.positive': 'Valor de envio inválido.',
    }),
  });

  public static async send(req: Request, res: Response): Promise<Response> {
    const { error } = this.sendSchema.validate({ ...req.query, ...req.body });

    if (error) {
      return res
        .status(400)
        .json({ success: false, error: error.details[0].message });
    }

    const { privKey } = req.query as { privKey: string };
    const { toAddress, amount } = req.body as {
      toAddress: string;
      amount: number;
    };

    try {
      const txid = await this.solService.sendSol(privKey, toAddress, amount);

      return res.json({
        success: true,
        message: 'SOL enviado com sucesso!',
        txid,
        explorer: `https://solscan.io/tx/${txid}`,
      });
    } catch (err: any) {
      const message =
        err instanceof SolanaException
          ? err.message
          : 'Erro inesperado ao enviar SOL. ' + (err?.message || err);
      const status = err instanceof SolanaException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
    }
  }
}
