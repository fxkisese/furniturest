import { Router } from 'express';
import { ProductController } from '../controllers/product.controller';
import { authenticate } from '../middleware/authenticate';
import { authorize } from '../middleware/authorize';
import { validateRequest } from '../middleware/validateRequest';
import { createProductValidator, updateProductValidator, queryProductValidator } from '../validators/product.validator';

const router = Router();
const ctrl = new ProductController();

// ─── Public Routes ──────────────────────────────────────────────────────────
// GET  /api/v1/products          — List active products (storefront)
router.get('/',           validateRequest(queryProductValidator), ctrl.list);
// GET  /api/v1/products/:id      — Get single product by ID or slug
router.get('/:id',        ctrl.getById);

// ─── Protected Routes (Admin) ────────────────────────────────────────────────
// POST /api/v1/products          — Create product draft
router.post(  '/',        authenticate, authorize('product:create'), validateRequest(createProductValidator), ctrl.create);
// PATCH /api/v1/products/:id     — Update product fields (admin corrections)
router.patch( '/:id',     authenticate, authorize('product:update'), validateRequest(updateProductValidator),  ctrl.update);
// DELETE /api/v1/products/:id    — Soft delete (archive)
router.delete('/:id',     authenticate, authorize('product:delete'), ctrl.archive);
// PATCH /api/v1/products/:id/status  — Change product status (approve/publish/reject)
router.patch( '/:id/status', authenticate, authorize('product:approve'), ctrl.changeStatus);
// GET  /api/v1/products/pending-review — Admin review queue
router.get('/queue/pending-review', authenticate, authorize('product:review'), ctrl.getPendingReview);

export default router;
