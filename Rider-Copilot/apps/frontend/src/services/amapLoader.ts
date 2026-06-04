let loadPromise: Promise<void> | null = null

/**
 * 动态加载高德地图 JS API 2.0（单例，避免重复插入 script）。
 */
export function loadAmapScript(apiKey: string): Promise<void> {
  const key = apiKey.trim()
  if (!key) return Promise.reject(new Error('empty AMap key'))
  if (typeof window === 'undefined') return Promise.reject(new Error('no window'))
  if (window.AMap) return Promise.resolve()

  if (!loadPromise) {
    loadPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.async = true
      script.src = `https://webapi.amap.com/maps?v=2.0&key=${encodeURIComponent(key)}`
      script.onload = () => resolve()
      script.onerror = () => {
        loadPromise = null
        reject(new Error('Failed to load AMap script'))
      }
      document.head.appendChild(script)
    })
  }
  return loadPromise
}
