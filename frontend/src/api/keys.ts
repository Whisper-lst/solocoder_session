import { apiClient } from './client';
import type {
  DeviceKeysUpload,
  KeyBundle,
  IdentityKeyUpload,
  SignedPreKeyUpload,
  OneTimePreKeyUpload,
} from '@/models/types';


export const keysAPI = {
  async uploadKeys(data: DeviceKeysUpload): Promise<{ message: string; oneTimePreKeysCount: number }> {
    const response = await apiClient.post<{ message: string; oneTimePreKeysCount: number }>('/keys/upload', data);
    return response;
  },


  async getKeyCounts(): Promise<{
    identityKeys: number;
    signedPreKeys: number;
    oneTimePreKeys: number;
  }> {
    const response = await apiClient.get<{
      identityKeys: number;
      signedPreKeys: number;
      oneTimePreKeys: number;
    }>('/keys/count');
    return response;
  },


  async claimKeyBundle(userId: string): Promise<KeyBundle> {
    const response = await apiClient.get<KeyBundle>(`/keys/claim/${userId}`);
    return response;
  },


  async saveSession(
    sessionId: string,
    recipientId: string,
    sessionData: string
  ): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>('/keys/session/save', null, {
      params: {
        session_id: sessionId,
        recipient_id: recipientId,
        session_data: sessionData,
      },
    });
    return response;
  },


  async getSessions(recipientId: string): Promise<{
    sessions: Array<{
      sessionId: string;
      sessionData: string;
      version: string;
      updatedAt: string;
    }>;
  }> {
    const response = await apiClient.get<{
      sessions: Array<{
        sessionId: string;
        sessionData: string;
        version: string;
        updatedAt: string;
      }>;
    }>(`/keys/session/${recipientId}`);
    return response;
  },


  async uploadIdentityKey(publicKey: string, signature?: string): Promise<void> {
    const data: IdentityKeyUpload = { publicKey, signature };
    await apiClient.post('/keys/upload', { identityKey: data });
  },


  async uploadSignedPreKey(keyId: string, publicKey: string, signature: string): Promise<void> {
    const data: SignedPreKeyUpload = { keyId, publicKey, signature };
    await apiClient.post('/keys/upload', { signedPreKey: data });
  },


  async uploadOneTimePreKeys(preKeys: OneTimePreKeyUpload[]): Promise<void> {
    await apiClient.post('/keys/upload', { oneTimePreKeys: preKeys });
  },
};


export default keysAPI;
