import axios from 'axios'
import type { AxiosInstance, AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'

const api: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// 请求拦截器 - 根据数据类型设置 Content-Type
api.interceptors.request.use((config) => {
  // 如果是 FormData,删除 Content-Type 让浏览器自动设置
  if (config.data instanceof FormData) {
    if (config.headers) {
      delete config.headers['Content-Type']
    }
  } else if (!config.headers?.['Content-Type']) {
    // 其他情况默认使用 JSON
    config.headers = config.headers || {}
    config.headers['Content-Type'] = 'application/json'
  }
  return config
})

// 响应拦截器
api.interceptors.response.use(
  (response: AxiosResponse) => response.data,
  (error) => {
    // 处理错误信息
    let message = '请求失败'
    
    if (error.response?.data) {
      const data = error.response.data
      
      // 处理 FastAPI 的验证错误格式
      if (data.detail) {
        if (Array.isArray(data.detail)) {
          // Pydantic 验证错误
          message = data.detail.map((err: any) => err.msg).join('; ')
        } else if (typeof data.detail === 'string') {
          message = data.detail
        } else {
          message = JSON.stringify(data.detail)
        }
      }
    } else if (error.message) {
      message = error.message
    }
    
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  }
)

export default api
