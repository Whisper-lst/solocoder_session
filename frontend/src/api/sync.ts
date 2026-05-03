import { apiClient } from './client';
import type { SyncResponse, InitialSyncResponse } from '@/models/types';


export const syncAPI = {
  async sync(options?: {
    since?: string;
    timeout?: number;
    filter?: Record<string, any>;
  }): Promise<SyncResponse> {
    const params: Record<string, any> = {};
    if (options?.since) params.since = options.since;
    if (options?.timeout) params.timeout = options.timeout;

    const response = await apiClient.post<SyncResponse>('/sync', {
      ...options,
    });
    return response;
  },


  async initialSync(): Promise<InitialSyncResponse> {
    const response = await apiClient.get<InitialSyncResponse>('/sync/initial');
    return response;
  },


  async startLongPolling(
    since: string,
    onUpdate: (response: SyncResponse) => void,
    timeout: number = 30000
  ): Promise<void> {
    let currentSince = since;

    const poll = async () => {
      try {
        const response = await this.sync({
          since: currentSince,
          timeout,
        });

        onUpdate(response);
        currentSince = response.nextBatch;

        setTimeout(poll, 1000);
      } catch (error) {
        console.error('Sync error:', error);
        setTimeout(poll, 5000);
      }
    };

    await poll();
  },
};


export default syncAPI;
