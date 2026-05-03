export type RoomType = 'direct' | 'group' | 'public';
export type RoomMemberRole = 'owner' | 'admin' | 'member';
export type MessageType = 'text' | 'image' | 'file' | 'voice' | 'video' | 'location' | 'sticker' | 'encrypted' | 'room_event';
export type MessageStatus = 'sending' | 'sent' | 'delivered' | 'read' | 'failed';


export interface User {
  id: string;
  username: string;
  email?: string;
  displayName?: string;
  avatarUrl?: string;
  statusMessage?: string;
  isActive: boolean;
  isVerified: boolean;
  lastSeen?: Date;
  createdAt: Date;
  updatedAt: Date;
}


export interface UserCreate {
  username: string;
  password: string;
  email?: string;
  displayName?: string;
}


export interface UserLogin {
  username: string;
  password: string;
}


export interface Token {
  accessToken: string;
  tokenType: string;
  expiresIn: number;
  user: User;
}


export interface Room {
  id: string;
  roomType: RoomType;
  name?: string;
  description?: string;
  avatarUrl?: string;
  isEncrypted: boolean;
  encryptionAlgorithm: string;
  creatorId: string;
  isPublic: boolean;
  joinRule: string;
  createdAt: Date;
  updatedAt: Date;
  memberCount: number;
}


export interface RoomCreate {
  roomType: RoomType;
  name?: string;
  description?: string;
  invitedUsers: string[];
  isEncrypted: boolean;
  isPublic: boolean;
}


export interface RoomMember {
  id: string;
  roomId: string;
  userId: string;
  role: RoomMemberRole;
  displayName?: string;
  avatarUrl?: string;
  membership: string;
  invitedBy?: string;
  invitedAt?: Date;
  joinedAt: Date;
  leftAt?: Date;
}


export interface Message {
  id: string;
  eventId?: string;
  roomId: string;
  senderId: string;
  messageType: MessageType;
  status: MessageStatus;
  content?: string;
  encryptedContent?: string;
  encryptionInfo?: string;
  isEncrypted: boolean;
  isEdited: boolean;
  isDeleted: boolean;
  isEphemeral: boolean;
  expiresAt?: Date;
  replyToId?: string;
  createdAt: Date;
  updatedAt: Date;
}


export interface MessageCreate {
  roomId: string;
  messageType: MessageType;
  content?: string;
  encryptedContent?: string;
  encryptionInfo?: string;
  isEncrypted: boolean;
  isEphemeral: boolean;
  expiresAt?: Date;
  replyToId?: string;
}


export interface VoiceMessage {
  id: string;
  messageId: string;
  durationMs: number;
  mimeType: string;
  fileSize: number;
  fileUrl: string;
  fileHash?: string;
  isEncrypted: boolean;
  encryptionKey?: string;
  encryptionIv?: string;
  waveformData?: string;
  createdAt: Date;
}


export interface IdentityKey {
  publicKey: string;
  signature?: string;
}


export interface SignedPreKey {
  keyId: string;
  publicKey: string;
  signature: string;
}


export interface OneTimePreKey {
  keyId: string;
  publicKey: string;
}


export interface DeviceKeysUpload {
  identityKey: IdentityKey;
  signedPreKey: SignedPreKey;
  oneTimePreKeys: OneTimePreKey[];
}


export interface KeyBundle {
  identityKey: string;
  signedPreKey: {
    keyId: string;
    publicKey: string;
    signature: string;
  };
  oneTimePreKey?: {
    keyId: string;
    publicKey: string;
  };
  userId: string;
  deviceId?: string;
}


export interface EncryptedMessage {
  algorithm: string;
  ciphertext: string;
  senderKey: string;
  deviceId?: string;
  sessionId?: string;
}


export interface SyncResponse {
  nextBatch: string;
  rooms: {
    join: Record<string, any>;
    invite: Record<string, any>;
    leave: Record<string, any>;
  };
  presence: Record<string, any>;
  accountData: Record<string, any>;
  toDevice: Record<string, any>;
  deviceLists: Record<string, any>;
}


export interface InitialSyncResponse {
  nextBatch: string;
  rooms: {
    id: string;
    roomType: RoomType;
    name?: string;
    description?: string;
    avatarUrl?: string;
    isEncrypted: boolean;
    memberCount: number;
    latestMessage?: {
      id: string;
      senderId: string;
      content?: string;
      messageType: MessageType;
      isEncrypted: boolean;
      createdAt: string;
    };
    createdAt: string;
    updatedAt: string;
  }[];
  user: {
    id: string;
    username: string;
    displayName?: string;
    avatarUrl?: string;
    statusMessage?: string;
  };
}
