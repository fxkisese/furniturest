import { Response, NextFunction } from 'express';
import { AuthenticatedRequest } from './authenticate';
import { createError } from './errorHandler';

/**
 * RBAC authorization middleware.
 * Checks that the authenticated user holds the required permission.
 *
 * @param permission  The permission string required, e.g. 'product:create'
 */
export const authorize = (permission: string) =>
  (req: AuthenticatedRequest, _res: Response, next: NextFunction): void => {
    if (!req.user) {
      return next(createError('Unauthenticated', 401, 'UNAUTHORIZED'));
    }

    const hasPermission = req.user.permissions.includes(permission);
    if (!hasPermission) {
      return next(
        createError(
          `You do not have permission to perform this action: ${permission}`,
          403,
          'FORBIDDEN'
        )
      );
    }

    next();
  };
