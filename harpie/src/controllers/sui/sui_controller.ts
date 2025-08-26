import { Request, Response } from 'express';
import Joi from 'joi';
import { SuiService } from '../../services/sui_service';
import { SuiException } from '../../exceptions/SuiException';

export class SuiController {
  private static suiService = new SuiService();

  private static getBalanceSchema = Joi.object({
    privKey: Joi.string().required().messages({
      'any.required': 'É necessário informar a chave privada SUI.',
      'string.empty': 'É necessário informar a chave privada SUI.',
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
      const { address } =
        await this.suiService.getWalletFromPrivateKey(privKey);
      const balance = await this.suiService.getSuiBalance(privKey);

      return res.json({
        success: true,
        address,
        balance,
      });
    } catch (err: any) {
      const message =
        err instanceof SuiException
          ? err.message
          : 'Erro inesperado ao consultar saldo SUI. ' + (err?.message || err);
      const status = err instanceof SuiException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
    }
  }

  public static async createWallet(
    req: Request,
    res: Response,
  ): Promise<Response> {
    try {
      const wallet = await this.suiService.suiWallet.generateWallet();

      return res.json({
        success: true,
        message: 'Wallet SUI criada com sucesso!',
        wallet: {
          privateKey: wallet.privateKey,
          publicKey: wallet.publicKey,
          address: wallet.address,
        },
      });
    } catch (err: any) {
      const message =
        err instanceof SuiException
          ? err.message
          : 'Erro inesperado ao criar wallet SUI. ' + (err?.message || err);
      return res.status(500).json({ success: false, error: message });
    }
  }

  private static sendSchema = Joi.object({
    privKey: Joi.string().required().messages({
      'any.required': 'Chave privada é obrigatória.',
      'string.empty': 'Chave privada é obrigatória.',
    }),
    toAddress: Joi.string()
      .pattern(/^0x[a-fA-F0-9]{64}$/)
      .required()
      .messages({
        'any.required': 'Endereço de destino é obrigatório.',
        'string.pattern.base': 'Endereço SUI inválido.',
      }),
    amount: Joi.number().positive().required().messages({
      'any.required': 'Valor de envio é obrigatório.',
      'number.base': 'Valor deve ser numérico.',
      'number.positive': 'Valor deve ser maior que zero.',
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
      const txHash = await this.suiService.sendSui(privKey, toAddress, amount);

      return res.json({
        success: true,
        message: 'SUI enviado com sucesso!',
        txHash,
        explorer: `https://suiexplorer.com/txblock/${txHash}?network=mainnet`,
      });
    } catch (err: any) {
      const message =
        err instanceof SuiException
          ? err.message
          : 'Erro inesperado ao enviar SUI. ' + (err?.message || err);
      const status = err instanceof SuiException ? 400 : 500;
      return res.status(status).json({ success: false, error: message });
    }
  }
}
