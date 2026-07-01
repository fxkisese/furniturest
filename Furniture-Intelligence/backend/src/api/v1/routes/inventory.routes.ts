import { Router } from 'express';
import { InventoryController } from '../controllers/inventory.controller';
import { authenticate } from '../middleware/authenticate';
import { authorize } from '../middleware/authorize';

const router = Router();
const ctrl = new InventoryController();

router.get('/',                             authenticate, authorize('inventory:read'),   ctrl.list);
router.get('/low-stock',                    authenticate, authorize('inventory:read'),   ctrl.getLowStock);
router.get('/:productId',                   authenticate, authorize('inventory:read'),   ctrl.getByProduct);
router.get('/warehouse/:warehouseId',       authenticate, authorize('inventory:read'),   ctrl.getByWarehouse);
router.patch('/:productId/:warehouseId',    authenticate, authorize('inventory:update'), ctrl.updateStock);
router.post('/reorder/:productId',          authenticate, authorize('inventory:update'), ctrl.triggerReorder);
router.get('/warehouses',                   authenticate, ctrl.getWarehouses);

export default router;
