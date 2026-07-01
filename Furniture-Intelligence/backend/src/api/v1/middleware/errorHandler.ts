import { Request, Response, NextFunction } from 'express';
import { logger } from '../../../utils/logger';

export interface AppError extends Error {
  statusCode?: number;
  code?: string;
  isOperational?: boolean;
}

export const errorHandler = (
  err: AppError,
  _req: Request,
  res: Response,
  _next: NextFunction
): void => {
  const statusCode = err.statusCode || 500;
  const isOperational = err.isOperational ?? (statusCode < 500);

  // Log every server error
  if (statusCode >= 500) {
    logger.error({
      message: err.message,
      stack: err.stack,
      code: err.code,
    });
  }

  res.status(statusCode).json({
    success: false,
    error: {
      code: err.code || 'INTERNAL_SERVER_ERROR',
      message: isOperational ? err.message : 'An unexpected error occurred',
      ...(process.env.NODE_ENV === 'development' && { stack: err.stack }),
    },
  });
};

// Helper: create typed operational errors
export const createError = (message: string, statusCode: number, code: string): AppError => {
  const err: AppError = new Error(message);
  err.statusCode = statusCode;
  err.code = code;
  err.isOperational = true;
  return err;
};

export const notFound = (_req: Request, _res: Response, next: NextFunction): void => {
  next(createError('Resource not found', 404, 'NOT_FOUND'));
};
