import { apiClient } from './client';
import type { Message, MessageCreate, VoiceMessage, MessageType, MessageStatus } from '@/models/types';


export const messagesAPI = {
  async send(data: MessageCreate): Promise<Message> {
    const response = await apiClient.post<Message>('/messages', data);
    return response;
  },


  async getRoomMessages(
    roomId: string,
    options?: {
      limit?: number;
      offset?: number;
      fromTime?: Date;
    }
  ): Promise<Message[]> {
    const params: Record<string, any> = {};
    if (options?.limit) params.limit = options.limit;
    if (options?.offset) params.offset = options.offset;
    if (options?.fromTime) params.from_time = options.fromTime.toISOString();

    const response = await apiClient.get<Message[]>(`/messages/room/${roomId}`, { params });
    return response;
  },


  async getMessage(messageId: string): Promise<Message> {
    const response = await apiClient.get<Message>(`/messages/${messageId}`);
    return response;
  },


  async editMessage(messageId: string, newContent: string): Promise<Message> {
    const response = await apiClient.put<Message>(`/messages/${messageId}`, null, {
      params: { new_content: newContent },
    });
    return response;
  },


  async deleteMessage(messageId: string): Promise<{ message: string }> {
    const response = await apiClient.delete<{ message: string }>(`/messages/${messageId}`);
    return response;
  },


  async markAsRead(messageId: string): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>(`/messages/${messageId}/read`);
    return response;
  },


  async sendTextMessage(roomId: string, content: string, isEncrypted: boolean = true): Promise<Message> {
    const data: MessageCreate = {
      roomId,
      messageType: isEncrypted ? 'encrypted' : 'text',
      content: isEncrypted ? undefined : content,
      encryptedContent: isEncrypted ? content : undefined,
      isEncrypted,
      isEphemeral: false,
    };
    return this.send(data);
  },


  async sendEncryptedMessage(roomId: string, encryptedContent: string, encryptionInfo?: string): Promise<Message> {
    const data: MessageCreate = {
      roomId,
      messageType: 'encrypted',
      encryptedContent,
      encryptionInfo,
      isEncrypted: true,
      isEphemeral: false,
    };
    return this.send(data);
  },


  async sendEphemeralMessage(
    roomId: string,
    content: string,
    expiresAt: Date,
    isEncrypted: boolean = true
  ): Promise<Message> {
    const data: MessageCreate = {
      roomId,
      messageType: isEncrypted ? 'encrypted' : 'text',
      content: isEncrypted ? undefined : content,
      encryptedContent: isEncrypted ? content : undefined,
      isEncrypted,
      isEphemeral: true,
      expiresAt,
    };
    return this.send(data);
  },


  async createVoiceMessage(voiceData: {
    messageId: string;
    durationMs: number;
    mimeType?: string;
    fileSize: number;
    fileUrl: string;
    fileHash: string;
    isEncrypted?: boolean;
    encryptionKey?: string;
    encryptionIv?: string;
    waveformData?: string;
  }): Promise<VoiceMessage> {
    const response = await apiClient.post<VoiceMessage>('/messages/voice', voiceData);
    return response;
  },


  async getVoiceMessage(messageId: string): Promise<VoiceMessage> {
    const response = await apiClient.get<VoiceMessage>(`/messages/voice/${messageId}`);
    return response;
  },
};


export default messagesAPI;
