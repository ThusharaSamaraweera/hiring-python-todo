import axios, { type AxiosRequestConfig } from 'axios'

import { apiClient } from './client'
import { TodoStatus } from '../types'
import type {
  ApiErrorResponse,
  ApiResponse,
  CreateTodoInput,
  PaginatedTodos,
  Todo,
  TodoQuery,
  UpdateTodoInput,
} from '../types'

export class ApiError extends Error {
  readonly statusCode: number
  readonly errorCode: string
  readonly isCustomError: boolean
  readonly errors?: ApiErrorResponse['errors']

  constructor(response: ApiErrorResponse, cause?: unknown) {
    super(response.message, { cause })
    this.name = 'ApiError'
    this.statusCode = response.statusCode
    this.errorCode = response.errorCode
    this.isCustomError = response.isCustomError
    this.errors = response.errors
  }
}

function isApiErrorResponse(value: unknown): value is ApiErrorResponse {
  if (!value || typeof value !== 'object') return false

  const response = value as Record<string, unknown>
  return (
    response.status === 'error' &&
    typeof response.statusCode === 'number' &&
    typeof response.message === 'string' &&
    response.message.trim().length > 0 &&
    typeof response.errorCode === 'string' &&
    typeof response.isCustomError === 'boolean'
  )
}

function normalizeApiError(error: unknown): Error {
  if (axios.isAxiosError<ApiErrorResponse>(error)) {
    const response = error.response?.data
    if (isApiErrorResponse(response)) {
      return new ApiError(response, error)
    }

    if (!error.response) {
      return new Error('Unable to reach the TODO API.', { cause: error })
    }

    return new Error('The TODO API request failed.', { cause: error })
  }

  return new Error('The TODO API request failed.', { cause: error })
}

async function request<T>(
  path: string,
  options?: AxiosRequestConfig,
): Promise<T> {
  try {
    const response = await apiClient.request<ApiResponse<T>>({
      url: path,
      ...options,
    })
    return response.data.data
  } catch (error: unknown) {
    throw normalizeApiError(error)
  }
}

export function createTodo(input: CreateTodoInput): Promise<Todo> {
  return request<Todo>('/todos', {
    method: 'POST',
    data: input,
  })
}

export function updateTodoStatus(todoId: string): Promise<Todo> {
  return request<Todo>(`/todos/${todoId}/done`, { method: 'PATCH' })
}

export function updateTodo(todoId: string, input: UpdateTodoInput): Promise<Todo> {
  return request<Todo>(`/todos/${todoId}`, { method: 'PUT', data: input })
}

export function deleteTodo(todoId: string): Promise<void> {
  return apiClient
    .delete<void>(`/todos/${todoId}`)
    .then(() => undefined)
    .catch((error: unknown) => {
      throw normalizeApiError(error)
    })
}

export function fetchTodos(query: TodoQuery): Promise<PaginatedTodos> {
  const done =
    query.status === TodoStatus.ALL
      ? undefined
      : query.status === TodoStatus.COMPLETED

  const search = query.search.trim()

  return request<PaginatedTodos>('/todos', {
    params: {
      page: query.page,
      limit: query.limit,
      done,
      sort: query.sort,
      ...(search ? { search } : {}),
    },
  })
}
