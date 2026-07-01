import { Router } from 'express';
import { AuthController } from '../controllers/auth.controller';
import { validateRequest } from '../middleware/validateRequest';
import { loginValidator, registerValidator, refreshTokenValidator } from '../validators/auth.validator';
import { authenticate } from '../middleware/authenticate';

const router = Router();
const ctrl = new AuthController();

router.post('/register',      validateRequest(registerValidator),     ctrl.register);
router.post('/login',         validateRequest(loginValidator),        ctrl.login);
router.post('/refresh',       validateRequest(refreshTokenValidator), ctrl.refreshToken);
router.post('/logout',        authenticate,                           ctrl.logout);
router.post('/forgot-password',                                       ctrl.forgotPassword);
router.post('/reset-password',                                        ctrl.resetPassword);
router.get('/me',             authenticate,                           ctrl.getMe);

export default router;
