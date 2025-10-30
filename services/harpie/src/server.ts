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
import { UniversalGateway } from './middleware/globalGetewayManager';
import { testGateway } from './middleware/testGateway';

const app = express();

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 100,
});

app.use(limiter);

app.use(Logger.log);

app.use(bodyParser.json());

app.use(
  helmet({
    contentSecurityPolicy: false,
    crossOriginEmbedderPolicy: true,
    crossOriginResourcePolicy: { policy: 'same-origin' },
  }),
);

app.use('/api-docs', swaggerUi.serve, swaggerUi.setup(swaggerSpec));

app.use(compression());

app.use(
  cors({
    origin: ['http://localhost:5173'], // The application's CORS
    methods: ['GET', 'POST', 'PUT', 'DELETE'],
    allowedHeaders: ['Content-Type', 'Authorization'],
  }),
);

// This is the proxy configuration, you can change it if you need to
UniversalGateway.configure({
  gatewayUrl:
    process.env.GATEWAY_URL || 'http://gateway.railway.internal:3000/proxy',
  proxyType: 'tor',
});

UniversalGateway.enable();

testGateway();

app.use('/api/sol', solana_router);
app.use('/api/usdt', solana_usdt_router);
app.use('/api/btc', btc_router);
app.use('/api/sui', sui_router);

const server = http.createServer(app);

export { server, app };
