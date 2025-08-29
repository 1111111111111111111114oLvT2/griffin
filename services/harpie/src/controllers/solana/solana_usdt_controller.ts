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
      privKey: Joi.string().required().messages({
        'any.required': 'É necessário informar uma chave privada válida.',
        'string.empty': 'É necessário informar uma chave privada válida.',
      }),
    }).strict();

    const { error, value } = schema.validate(req.query);
    if (error) {
      return res
        .status(400)
        .json({ success: false, error: error.details[0].message });
    }

    try {
      const wallet = this.solService.getWalletFromPrivateKey(value.privKey);
      const pubKey = wallet.publicKey;

      const [usdtBalance, solBalance] = await Promise.all([
        this.solService.getUsdtBalance(pubKey),
        this.solService.getSolBalance(pubKey),
      ]);

      return res.status(200).json({
        success: true,
        address: pubKey.toBase58(),
        balances: {
          usdt: usdtBalance,
          sol: solBalance,
        },
      });
    } catch (err: any) {
      console.error('Erro ao obter saldo USDT:', err);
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
      privKey: Joi.string().required().messages({
        'any.required': 'Chave privada é obrigatória.',
        'string.empty': 'Chave privada é obrigatória.',
      }),
      toAddress: Joi.string().required().messages({
        'any.required': 'Endereço de destino é obrigatório.',
        'string.empty': 'Endereço de destino é obrigatório.',
      }),
      amount: Joi.number().positive().required().messages({
        'any.required': 'Valor de envio é obrigatório.',
        'number.base': 'Valor de envio inválido.',
        'number.positive': 'Valor de envio deve ser positivo.',
      }),
    }).strict();

    const { error, value } = schema.validate({ ...req.query, ...req.body });
    if (error) {
      return res
        .status(400)
        .json({ success: false, error: error.details[0].message });
    }

    try {
      if (!this.solService.isValidSolanaAddress(value.toAddress)) {
        return res.status(400).json({
          success: false,
          error: 'Endereço de destino inválido.',
        });
      }

      const wallet = this.solService.getWalletFromPrivateKey(value.privKey);
      const fromAddress = wallet.publicKey.toBase58();

      const [usdtBalance, solBalance] = await Promise.all([
        this.solService.getUsdtBalance(wallet.publicKey),
        this.solService.getSolBalance(wallet.publicKey),
      ]);

      if (usdtBalance < value.amount) {
        return res.status(400).json({
          success: false,
          error: `Saldo USDT insuficiente. Disponível: ${usdtBalance} USDT, Solicitado: ${value.amount} USDT`,
        });
      }

      if (solBalance < 0.002) {
        return res.status(400).json({
          success: false,
          error: `SOL insuficiente para taxas de transação. Necessário pelo menos 0.002 SOL, disponível: ${solBalance} SOL`,
        });
      }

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
        details: {
          from: fromAddress,
          to: value.toAddress,
          amount: value.amount,
          timestamp: new Date().toISOString(),
        },
      });
    } catch (err: any) {
      console.error('Erro ao enviar USDT:', err);

      const logs = err.logs || err.transactionLogs || undefined;

      let errorMessage =
        err instanceof SolanaException
          ? err.message
          : 'Erro inesperado ao enviar USDT. ' + (err?.message || err);

      if (errorMessage.includes('insufficient funds')) {
        errorMessage = 'Fundos insuficientes para completar a transação.';
      } else if (errorMessage.includes('TokenAccountNotFoundError')) {
        errorMessage =
          'Conta de token não encontrada. Verifique se a carteira já recebeu USDT antes.';
      } else if (errorMessage.includes('invalid account data')) {
        errorMessage =
          'Dados de conta inválidos. Pode ser necessário criar a conta de token primeiro.';
      }

      const status = err instanceof SolanaException ? 400 : 500;

      return res.status(status).json({
        success: false,
        error: errorMessage,
        logs,
        timestamp: new Date().toISOString(),
      });
    }
  }

  public static async validateAddress(
    req: Request,
    res: Response,
  ): Promise<Response> {
    const schema = Joi.object({
      address: Joi.string().required().messages({
        'any.required': 'Endereço é obrigatório.',
        'string.empty': 'Endereço é obrigatório.',
      }),
    });

    const { error, value } = schema.validate(req.query);
    if (error) {
      return res
        .status(400)
        .json({ success: false, error: error.details[0].message });
    }

    try {
      const isValid = this.solService.isValidSolanaAddress(value.address);
      return res.json({
        success: true,
        address: value.address,
        isValid,
        network: 'solana',
      });
    } catch (err: any) {
      console.error('Erro ao validar endereço Solana:', err);
      return res.status(500).json({
        success: false,
        error: 'Erro inesperado ao validar endereço.',
      });
    }
  }
}
