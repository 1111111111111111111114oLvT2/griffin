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

const app = express();

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 100,
});

app.use(limiter);

app.use(Logger.log);

app.use(bodyParser.json());

app.use(helmet());

app.use(
  cors({
    origin: ['http://localhost:5173'],
    methods: ['GET', 'POST', 'PUT', 'DELETE'],
    allowedHeaders: ['Content-Type', 'Authorization'],
  }),
);

app.use(compression());


app.use('/api/sol', solana_router);
app.use('/api/usdt', solana_usdt_router);

const server = http.createServer(app);

export { server, app };
