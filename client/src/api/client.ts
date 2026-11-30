import axios from 'axios'

const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()

if (!configuredApiBaseUrl) {
  throw new Error('VITE_API_BASE_URL is required to connect to the TODO API.')
}

let apiUrl: URL
try {
  apiUrl = new URL(configuredApiBaseUrl)
} catch (error) {
  throw new Error('VITE_API_BASE_URL must be a valid HTTP or HTTPS URL.', {
    cause: error,
  })
}

if (apiUrl.protocol !== 'http:' && apiUrl.protocol !== 'https:') {
  throw new Error('VITE_API_BASE_URL must use HTTP or HTTPS.')
}

export const apiClient = axios.create({
  baseURL: configuredApiBaseUrl,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10_000,
})
