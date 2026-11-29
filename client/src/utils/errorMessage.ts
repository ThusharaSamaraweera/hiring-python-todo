import { ApiError } from '../api/todoApi'

export function getErrorMessage(error: unknown, fallback: string): string {
  if (
    error instanceof ApiError &&
    error.isCustomError === true &&
    error.message.trim().length > 0
  ) {
    return error.message
  }

  return fallback
}
