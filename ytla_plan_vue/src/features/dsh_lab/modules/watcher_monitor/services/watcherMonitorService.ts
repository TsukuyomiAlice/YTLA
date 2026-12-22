import type { WatcherMonitorStatus } from '@/features/dsh_lab/modules/watcher_monitor/definitions/watcherMonitorTypes.ts'

export class WatcherMonitorService {
  constructor(private readonly apiBase: string) {}

  async getStatus(logLines?: number): Promise<WatcherMonitorStatus> {
    const query =
      logLines === undefined ? '' : `?log_lines=${encodeURIComponent(String(logLines))}`
    const response = await fetch(`${this.apiBase}/dsh_lab/watcher_monitor/status${query}`)
    let data: any = null
    try {
      data = await response.json()
    } catch {
      data = null
    }

    if (!response.ok || data?.success === false) {
      throw new Error(data?.message || data?.error || `请求失败（HTTP ${response.status}）`)
    }
    if (!data || !data.data) {
      throw new Error('服务端返回了空响应')
    }
    return data.data as WatcherMonitorStatus
  }
}
