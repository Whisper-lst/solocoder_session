import { apiClient } from './client';
import type { Room, RoomCreate, RoomMember, RoomType } from '@/models/types';


export const roomsAPI = {
  async create(data: RoomCreate): Promise<Room> {
    const response = await apiClient.post<Room>('/rooms', data);
    return response;
  },


  async getMyRooms(): Promise<Room[]> {
    const response = await apiClient.get<Room[]>('/rooms');
    return response;
  },


  async getRoom(roomId: string): Promise<Room> {
    const response = await apiClient.get<Room>(`/rooms/${roomId}`);
    return response;
  },


  async getRoomMembers(roomId: string): Promise<RoomMember[]> {
    const response = await apiClient.get<RoomMember[]>(`/rooms/${roomId}/members`);
    return response;
  },


  async joinRoom(roomId: string): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>(`/rooms/${roomId}/join`);
    return response;
  },


  async leaveRoom(roomId: string): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>(`/rooms/${roomId}/leave`);
    return response;
  },


  async inviteUser(roomId: string, userId: string): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>(`/rooms/${roomId}/invite/${userId}`);
    return response;
  },


  async createDirectChat(userId: string): Promise<Room> {
    const data: RoomCreate = {
      roomType: 'direct',
      invitedUsers: [userId],
      isEncrypted: true,
      isPublic: false,
    };
    return this.create(data);
  },


  async createGroupChat(name: string, userIds: string[]): Promise<Room> {
    const data: RoomCreate = {
      roomType: 'group',
      name,
      invitedUsers: userIds,
      isEncrypted: true,
      isPublic: false,
    };
    return this.create(data);
  },
};


export default roomsAPI;
