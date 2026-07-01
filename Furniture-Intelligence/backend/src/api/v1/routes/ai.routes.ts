import { Router } from 'express';
import { AIController } from '../controllers/ai.controller';
import { authenticate } from '../middleware/authenticate';
import { authorize } from '../middleware/authorize';

const router = Router();
const ctrl = new AIController();

// GET  /api/v1/ai/analyses/:productId     — Get all AI analyses for a product
router.get('/analyses/:productId',          authenticate, ctrl.getAnalyses);
// GET  /api/v1/ai/predictions/:productId  — Get latest AI prediction for a product
router.get('/predictions/:productId',       authenticate, ctrl.getPredictions);
// POST /api/v1/ai/reanalyse/:productId    — Trigger a re-analysis (e.g. after new image added)
router.post('/reanalyse/:productId',        authenticate, authorize('ai:reanalyse'), ctrl.reanalyse);
// PATCH /api/v1/ai/corrections/:predictionId — Submit admin corrections to a prediction
router.patch('/corrections/:predictionId',  authenticate, authorize('product:update'), ctrl.submitCorrection);
// GET  /api/v1/ai/confidence/report       — Confidence score report across all products
router.get('/confidence/report',            authenticate, authorize('analytics:read'),  ctrl.confidenceReport);
// GET  /api/v1/ai/pipeline/status/:runId  — Get status of a specific pipeline run
router.get('/pipeline/status/:runId',       authenticate, ctrl.getPipelineRunStatus);

export default router;
