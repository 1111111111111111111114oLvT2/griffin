import _express, { Request, Response, Router } from 'express';
import { SolanaUsdtController } from '../../controllers/solana/solana_usdt_controller';

const solana_usdt_router = Router();

solana_usdt_router.get('/', async (req: Request, res: Response) =>
  SolanaUsdtController.getBalance(req, res),
);

solana_usdt_router.post('/', async (req: Request, res: Response) =>
  SolanaUsdtController.send(req, res),
);

export { solana_usdt_router };
