import _express, { Request, Response, Router } from 'express';
import { SuiController } from '../../controllers/sui/sui_controller';

const sui_router = Router();

sui_router.get('/balance', async (req: Request, res: Response) =>
  SuiController.getBalance(req, res),
);

sui_router.post('/wallet', async (req: Request, res: Response) =>
  SuiController.createWallet(req, res),
);

sui_router.post('/send', async (req: Request, res: Response) => {
  SuiController.send(req, res);
});

export { sui_router };
