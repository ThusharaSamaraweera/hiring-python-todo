export interface ApiResponse<T> {
  status: 'success'
  statusCode: number
  data: T
  message?: string
}

export interface ValidationFieldError {
  field: string
  message: string
}

export interface ApiErrorResponse {
  status: 'error'
  statusCode: number
  message: string
  errorCode: string
  isCustomError: boolean
  errors?: ValidationFieldError[]
}

export interface Todo {
  id: string
  title: string
  description: string | null
  done: boolean
  created_at: string
  updated_at: string
}

export interface CreateTodoInput {
  title: string
  description?: string
}

export interface PaginatedTodos {
  items: Todo[]
  pagination: {
    page: number
    limit: number
    totalItems: number
    totalPages: number
  }
}

export const TodoStatus = {
  ALL: 'all',
  PENDING: 'pending',
  COMPLETED: 'completed',
} as const

export type TodoStatus = (typeof TodoStatus)[keyof typeof TodoStatus]

export interface TodoQuery {
  search: string
  status: TodoStatus
}
