import axios from 'axios'
import type { Plugin } from '#app'

const setupApi: Plugin = (nuxtApp) => {
  const api = axios.create({
    baseURL: nuxtApp.$config.public.apiBase,
    timeout: 30000
  })

  api.interceptors.request.use(
    (config) => {
      const token = localStorage.getItem('token')
      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
      
      if (config.data instanceof FormData) {
        // 让 axios 为 FormData 自动设置带 boundary 的正确 Content-Type
        delete config.headers['Content-Type']
      } else if (!config.headers['Content-Type']) {
        config.headers['Content-Type'] = 'application/json'
      }
      
      return config
    },
    (error) => {
      return Promise.reject(error)
    }
  )

  api.interceptors.response.use(
    (response) => {
      return response
    },
    (error) => {
      if (error.response?.status === 401) {
        const currentPath = window.location.pathname
        if (currentPath !== '/login') {
          window.location.href = '/login'
        }
      }
      return Promise.reject(error)
    }
  )

  nuxtApp.provide('api', api)
}

export default defineNuxtPlugin(setupApi)
export type ApiInstance = ReturnType<typeof axios.create>