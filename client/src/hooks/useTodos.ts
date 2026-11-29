import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'react-toastify'

import { createTodo, fetchTodos } from '../api'
import { TodoSort, TodoStatus, type CreateTodoInput, type TodoQuery } from '../types'
import { getErrorMessage } from '../utils/errorMessage'

export function useTodos() {
  const [todoQuery, setTodoQuery] = useState<TodoQuery>({
    page: 1,
    limit: 10,
    search: '',
    status: TodoStatus.ALL,
    sort: TodoSort.NEWEST,
  })
  const queryClient = useQueryClient()
  const todosQuery = useQuery({
    queryKey: ['todos', todoQuery],
    queryFn: () => fetchTodos(todoQuery),
    placeholderData: (previous) => previous,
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
    todoQuery,
    setTodoQuery,
    todosPage: todosQuery.data,
    isLoadingTodos: todosQuery.isLoading,
    isFetchingTodos: todosQuery.isFetching,
    hasTodoLoadError: todosQuery.isError,
    createTodo: createMutation.mutateAsync,
    isCreatingTodo: createMutation.isPending,
  }
}
