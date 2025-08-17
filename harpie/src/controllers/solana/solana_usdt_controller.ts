import Joi from 'joi';
import { Request, Response } from 'express';
import { SolanaService } from '../../services/solana_service';
import { SolanaException } from '../../exceptions/SolanaException';

export class SolanaUsdtController {
  private static solService = new SolanaService();

  public static async getBalance(
    req: Request,
    res: Response,
  ): Promise<Response> {
    const schema = Joi.object({
      privKey: Joi.string().required(),
    }).strict();

    const { error, value } = schema.validate(req.query);
    if (error) {
      return res
        .status(400)
        .json({ success: false, message: error.details[0].message });
    }

    try {
      const wallet = this.solService.getWalletFromPrivateKey(value.privKey);
      const pubKey = wallet.publicKey;

      const usdtBalance = await this.solService.getUsdtBalance(pubKey);

      return res.status(200).json({
        success: true,
        address: pubKey.toBase58(),
        usdt: usdtBalance,
      });
    } catch (err: any) {
      const message =
        err instanceof SolanaException
          ? err.message
          : 'Erro inesperado ao consultar saldo USDT. ' + (err?.message || err);
      const status = err instanceof SolanaException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
    }
  }

  public static async send(req: Request, res: Response): Promise<Response> {
    const schema = Joi.object({
      privKey: Joi.string().required(),
      toAddress: Joi.string().required(),
      amount: Joi.number().positive().required(),
    }).strict();

    const { error, value } = schema.validate({ ...req.query, ...req.body });
    if (error) {
      return res
        .status(400)
        .json({ success: false, message: error.details[0].message });
    }

    try {
      const wallet = this.solService.getWalletFromPrivateKey(value.privKey);
      const fromAddress = wallet.publicKey.toBase58();

      const txid = await this.solService.sendUsdt(
        value.privKey,
        fromAddress,
        value.toAddress,
        value.amount,
      );

      return res.status(200).json({
        success: true,
        message: 'USDT enviado com sucesso!',
        txid,
        explorer: `https://solscan.io/tx/${txid}`,
      });
    } catch (err: any) {
      const logs = err.logs ? err.logs : undefined;
      const message =
        err instanceof SolanaException
          ? err.message
          : 'Erro inesperado ao enviar USDT. ' + (err?.message || err);
      const status = err instanceof SolanaException ? 400 : 500;

      return res.status(status).json({
        success: false,
        error: message,
        logs,
      });
    }
  }
}
