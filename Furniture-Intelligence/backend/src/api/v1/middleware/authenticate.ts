import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';
import { config } from '../../../config/app.config';
import { createError } from './errorHandler';
import { redisClient } from '../../../db/redis';

export interface AuthenticatedRequest extends Request {
  user?: {
    id: string;
    email: string;
    roles: string[];
    permissions: string[];
  };
}

export const authenticate = async (
  req: AuthenticatedRequest,
  _res: Response,
  next: NextFunction
): Promise<void> => {
  try {
    const authHeader = req.headers.authorization;
    if (!authHeader?.startsWith('Bearer ')) {
      return next(createError('No token provided', 401, 'UNAUTHORIZED'));
    }

    const token = authHeader.split(' ')[1];

    // Check if token has been revoked (logout blacklist)
    const isRevoked = await redisClient.get(`blacklist:${token}`);
    if (isRevoked) {
      return next(createError('Token has been revoked', 401, 'TOKEN_REVOKED'));
    }

    const decoded = jwt.verify(token, config.JWT_SECRET) as {
      id: string;
      email: string;
      roles: string[];
      permissions: string[];
    };

    req.user = decoded;
    next();
  } catch (err) {
    if (err instanceof jwt.TokenExpiredError) {
      return next(createError('Token expired', 401, 'TOKEN_EXPIRED'));
    }
    return next(createError('Invalid token', 401, 'INVALID_TOKEN'));
  }
};
