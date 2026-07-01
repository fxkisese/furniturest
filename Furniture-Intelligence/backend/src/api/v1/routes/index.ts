import { Application } from 'express';
import productRoutes from './products.routes';
import categoryRoutes from './categories.routes';
import authRoutes from './auth.routes';
import uploadRoutes from './upload.routes';
import inventoryRoutes from './inventory.routes';
import orderRoutes from './orders.routes';
import analyticsRoutes from './analytics.routes';
import recommendationRoutes from './recommendations.routes';
import aiRoutes from './ai.routes';
import seoRoutes from './seo.routes';
import userRoutes from './users.routes';
import notificationRoutes from './notifications.routes';

const API_PREFIX = '/api/v1';

export const registerRoutes = (app: Application): void => {
  app.use(`${API_PREFIX}/auth`,            authRoutes);
  app.use(`${API_PREFIX}/users`,           userRoutes);
  app.use(`${API_PREFIX}/products`,        productRoutes);
  app.use(`${API_PREFIX}/categories`,      categoryRoutes);
  app.use(`${API_PREFIX}/upload`,          uploadRoutes);
  app.use(`${API_PREFIX}/inventory`,       inventoryRoutes);
  app.use(`${API_PREFIX}/orders`,          orderRoutes);
  app.use(`${API_PREFIX}/analytics`,       analyticsRoutes);
  app.use(`${API_PREFIX}/recommendations`, recommendationRoutes);
  app.use(`${API_PREFIX}/ai`,              aiRoutes);
  app.use(`${API_PREFIX}/seo`,             seoRoutes);
  app.use(`${API_PREFIX}/notifications`,   notificationRoutes);

  // Health check
  app.get('/health', (_req, res) => {
    res.json({ status: 'ok', timestamp: new Date().toISOString() });
  });
};
