import express from 'express';
import bodyParser from 'body-parser';
import http from 'http';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import compression from 'compression';
import cors from 'cors';
import { Logger } from './middleware/logger';

import { solana_router } from './routes/solana/solana_router';
import { solana_usdt_router } from './routes/solana/solana_usdt_router';
import { btc_router } from './routes/btc/btc_router';
import { sui_router } from './routes/sui/sui_router';
import { swaggerSpec, swaggerUi } from './utils/swagger';
import axios from 'axios';
import { UniversalGateway } from './middleware/globalGetewayManager';

const app = express();

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 100,
});

app.use(limiter);

app.use(Logger.log);

app.use(bodyParser.json());

app.use(helmet());

app.use('/api-docs', swaggerUi.serve, swaggerUi.setup(swaggerSpec));

app.use(
  cors({
    origin: ['http://localhost:5173'],
    methods: ['GET', 'POST', 'PUT', 'DELETE'],
    allowedHeaders: ['Content-Type', 'Authorization'],
  }),
);

app.use(compression());

UniversalGateway.configure({
  gatewayUrl: 'http://127.0.0.1:3000/proxy',
  proxyType: 'tor',
});

UniversalGateway.enable();

async function test() {
  const test = await UniversalGateway.testConnection();
  if (test.success) {
    console.log('Gateway funcionando! IP atual:', test.ip);
  } else {
    console.error('Erro no gateway:', test.error);
  }
}

test();

app.use((req, res, next) => {
  const stats = UniversalGateway.getDetailedStats();
  if (stats.blocked) {
    return res.status(503).json({
      error: 'Gateway instável ou offline. Operação bloqueada.',
    });
  }
  next();
});

app.use('/api/sol', solana_router);
app.use('/api/usdt', solana_usdt_router);
app.use('/api/btc', btc_router);
app.use('/api/sui', sui_router);

const server = http.createServer(app);

export { server, app };
