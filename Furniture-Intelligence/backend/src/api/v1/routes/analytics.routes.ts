import { Router } from 'express';
import { AnalyticsController } from '../controllers/analytics.controller';
import { authenticate } from '../middleware/authenticate';
import { authorize } from '../middleware/authorize';

const router = Router();
const ctrl = new AnalyticsController();

router.get('/dashboard',         authenticate, authorize('analytics:read'), ctrl.getDashboardSummary);
router.get('/sales',             authenticate, authorize('analytics:read'), ctrl.getSalesSummary);
router.get('/products/top',      authenticate, authorize('analytics:read'), ctrl.getTopProducts);
router.get('/products/views',    authenticate, authorize('analytics:read'), ctrl.getMostViewed);
router.get('/ai/confidence',     authenticate, authorize('analytics:read'), ctrl.getAIConfidenceStats);
router.get('/ai/pipeline',       authenticate, authorize('analytics:read'), ctrl.getPipelineStats);
router.post('/events',                                                       ctrl.trackEvent);

export default router;
