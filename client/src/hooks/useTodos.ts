import { useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'react-toastify'

import { createTodo, fetchTodos } from '../api'
import type { CreateTodoInput } from '../types'
import { getErrorMessage } from '../utils/errorMessage'

export function useTodos() {
  const queryClient = useQueryClient()
  const todosQuery = useQuery({
    queryKey: ['todos'],
    queryFn: () => fetchTodos(),
  })

  useEffect(() => {
    if (todosQuery.error) {
      toast.error(getErrorMessage(todosQuery.error, 'Unable to load TODOs. Please try again.'))
    }
  }, [todosQuery.error])

  const createMutation = useMutation({
    mutationFn: (input: CreateTodoInput) => createTodo(input),
    retry: false,
    onSuccess: () => {
      toast.success('TODO created successfully.')
      return queryClient.invalidateQueries({ queryKey: ['todos'] })
    },
    onError: (error) => {
      toast.error(getErrorMessage(error, 'Unable to create TODO. Please try again.'))
    },
  })

  return {
    todosPage: todosQuery.data,
    isLoadingTodos: todosQuery.isLoading,
    isFetchingTodos: todosQuery.isFetching,
    hasTodoLoadError: todosQuery.isError,
    createTodo: createMutation.mutateAsync,
    isCreatingTodo: createMutation.isPending,
  }
}
