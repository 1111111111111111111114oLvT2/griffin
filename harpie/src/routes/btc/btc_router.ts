import _express, { Request, Response, Router } from 'express';
import { BtcController } from '../../controllers/btc/btc_controller';

const btc_router = Router();

btc_router.get('/balance', async (req: Request, res: Response) =>
  BtcController.getBalance(req, res),
);

btc_router.post('/wallet', async (req: Request, res: Response) =>
  BtcController.createWallet(req, res),
);

btc_router.post('/send', async (req: Request, res: Response) => {
  BtcController.send(req, res);
});

export { btc_router };
