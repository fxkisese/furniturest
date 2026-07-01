import { Router } from 'express';
import { UploadController } from '../controllers/upload.controller';
import { authenticate } from '../middleware/authenticate';
import { authorize } from '../middleware/authorize';

const router = Router();
const ctrl = new UploadController();

// POST /api/v1/upload/presign    — Request presigned S3 PUT URLs for direct browser upload
router.post('/presign',  authenticate, authorize('product:create'), ctrl.getPresignedUrls);

// POST /api/v1/upload/confirm    — Called by S3 webhook when upload completes
// NOTE: This route uses a secret key validation, not a user JWT
router.post('/confirm',  ctrl.confirmUpload);

// POST /api/v1/upload/process    — Trigger the AI pipeline for confirmed uploads
router.post('/process',  authenticate, authorize('product:create'), ctrl.triggerPipeline);

// GET  /api/v1/upload/status/:draftId  — Poll pipeline status (fallback if WebSocket fails)
router.get('/status/:draftId', authenticate, ctrl.getPipelineStatus);

export default router;
