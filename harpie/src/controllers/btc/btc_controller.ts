import { Request, Response } from 'express';
import Joi from 'joi';
import { BtcService } from '../../services/btc_service';
import { BtcException } from '../../exceptions/BtcException';
import { PublicKey } from '@solana/web3.js';

export class BtcController {
  private static btcService = new BtcService();

  private static getBalanceSchema = Joi.object({
    privKey: Joi.string().required().messages({
      'any.required': 'É necessário informar uma chave privada BTC válida.',
      'string.empty': 'É necessário informar uma chave privada BTC válida.',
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
    const wallet = this.btcService.getWalletFromPrivateKey(privKey);

    try {
      const balance = await this.btcService.getBalance(privKey);

      return res.json({
        success: true,
        address: wallet.address,
        balance: balance,
      });
    } catch (err: any) {
      const message =
        err instanceof BtcException
          ? err.message
          : 'Erro inesperado ao consultar saldo BTC. ' + (err?.message || err);
      const status = err instanceof BtcException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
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
    amountSats: Joi.number().positive().required().messages({
      'any.required': 'Valor de envio inválido.',
      'number.base': 'Valor de envio inválido.',
      'number.positive': 'Valor de envio inválido.',
    }),
    feePerByte: Joi.number().positive().required().messages({
      'any.required': 'Taxa por byte é obrigatória.',
      'number.base': 'Taxa por byte inválida.',
      'number.positive': 'Taxa por byte inválida.',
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
    const { toAddress, amountSats, feePerByte } = req.body as {
      toAddress: string;
      amountSats: number;
      feePerByte: number;
    };

    try {
      const txid = await this.btcService.send(
        privKey,
        toAddress,
        amountSats,
        feePerByte,
      );

      return res.json({
        success: true,
        message: 'BTC enviado com sucesso!',
        txid,
        explorer: `https://blockstream.info/tx/${txid}`,
      });
    } catch (err: any) {
      const message =
        err instanceof BtcException
          ? err.message
          : 'Erro inesperado ao enviar BTC. ' + (err?.message || err);
      const status = err instanceof BtcException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
    }
  }

  public static async createWallet(
    req: Request,
    res: Response,
  ): Promise<Response> {
    try {
      const wallet = this.btcService.generateWallet();

      return res.json({
        success: true,
        message: 'Wallet BTC criada com sucesso!',
        wallet: {
          privateKeyWIF: wallet.privateKeyWIF,
          publicKey: wallet.publicKey,
          address: wallet.address,
        },
      });
    } catch (err: any) {
      const message =
        err instanceof BtcException
          ? err.message
          : 'Erro inesperado ao criar wallet BTC. ' + (err?.message || err);
      return res.status(500).json({ success: false, error: message });
    }
  }
}
