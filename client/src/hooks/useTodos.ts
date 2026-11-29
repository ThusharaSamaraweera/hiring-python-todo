import { useMutation } from '@tanstack/react-query'
import { toast } from 'react-toastify'

import { createTodo } from '../api'
import type { CreateTodoInput } from '../types'
import { getErrorMessage } from '../utils/errorMessage'

export function useTodos() {
  const createMutation = useMutation({
    mutationFn: (input: CreateTodoInput) => createTodo(input),
    retry: false,
    onSuccess: () => {
      toast.success('TODO created successfully.')
    },
    onError: (error) => {
      toast.error(getErrorMessage(error, 'Unable to create TODO. Please try again.'))
    },
  })

  return {
    createTodo: createMutation.mutateAsync,
    isCreatingTodo: createMutation.isPending,
  }
}
