import express from 'express';
import helmet from 'helmet';
import cors from 'cors';
import morgan from 'morgan';
import compression from 'compression';
import { createServer } from 'http';
import { Server as SocketServer } from 'socket.io';

import { config } from './config/app.config';
import { logger } from './utils/logger';
import { connectPostgres } from './db/postgres';
import { connectMongo } from './db/mongo';
import { connectRedis } from './db/redis';
import { connectKafka } from './events/kafka';
import { errorHandler } from './api/v1/middleware/errorHandler';
import { rateLimiter } from './api/v1/middleware/rateLimiter';
import { registerRoutes } from './api/v1/routes';
import { registerSocketHandlers } from './api/v1/middleware/socketHandlers';

const app = express();
const httpServer = createServer(app);

// ─── WebSocket Server ──────────────────────────────────────────────────────
export const io = new SocketServer(httpServer, {
  cors: { origin: config.FRONTEND_URL, credentials: true },
});
registerSocketHandlers(io);

// ─── Core Middleware ────────────────────────────────────────────────────────
app.use(helmet());
app.use(cors({ origin: config.FRONTEND_URL, credentials: true }));
app.use(compression());
app.use(express.json({ limit: '1mb' }));
app.use(express.urlencoded({ extended: true }));
app.use(morgan('combined', { stream: { write: (msg) => logger.http(msg.trim()) } }));
app.use(rateLimiter);

// ─── API Routes ─────────────────────────────────────────────────────────────
registerRoutes(app);

// ─── Global Error Handler ────────────────────────────────────────────────────
app.use(errorHandler);

// ─── Bootstrap ───────────────────────────────────────────────────────────────
const bootstrap = async () => {
  try {
    await connectPostgres();
    await connectMongo();
    await connectRedis();
    await connectKafka();

    httpServer.listen(config.PORT, () => {
      logger.info(`🚀 Backend API running on port ${config.PORT} [${config.NODE_ENV}]`);
      logger.info(`🔌 WebSocket server ready`);
    });
  } catch (err) {
    logger.error('Failed to start server:', err);
    process.exit(1);
  }
};

bootstrap();

export default app;
