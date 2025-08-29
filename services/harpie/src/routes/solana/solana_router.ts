import _express, { Request, Response, Router } from 'express';
import { SolanaController } from '../../controllers/solana/solana_controller';

const solana_router = Router();

solana_router.get('/balance', async (req: Request, res: Response) =>
  SolanaController.getBalance(req, res),
);

solana_router.post('/wallet', async (req: Request, res: Response) =>
  SolanaController.createWallet(req, res),
);

solana_router.post('/send', async (req: Request, res: Response) => {
  SolanaController.send(req, res);
});

export { solana_router };
