import { openDB, DBSchema, IDBPDatabase } from 'idb';
import type { Message, Room, User, VoiceMessage } from '@/models/types';


interface MessengerDB extends DBSchema {
  messages: {
    key: string;
    value: Message;
    indexes: { 'by-room': string; 'by-time': number };
  };
  rooms: {
    key: string;
    value: Room;
    indexes: { 'by-updated': number };
  };
  users: {
    key: string;
    value: User;
    indexes: { 'by-username': string };
  };
  sessions: {
    key: string;
    value: {
      sessionId: string;
      recipientId: string;
      sessionData: string;
      createdAt: number;
      lastUsedAt: number;
    };
  };
  voiceMessages: {
    key: string;
    value: VoiceMessage;
    indexes: { 'by-message': string };
  };
  preferences: {
    key: string;
    value: any;
  };
}


export class StorageService {
  private db: IDBPDatabase<MessengerDB> | null = null;
  private readonly dbName = 'e2e_messenger_db';
  private readonly dbVersion = 1;


  async init(): Promise<void> {
    if (this.db) return;

    this.db = await openDB<MessengerDB>(this.dbName, this.dbVersion, {
      upgrade(db) {
        if (!db.objectStoreNames.contains('messages')) {
          const messagesStore = db.createObjectStore('messages', { keyPath: 'id' });
          messagesStore.createIndex('by-room', 'roomId');
          messagesStore.createIndex('by-time', 'createdAt');
        }

        if (!db.objectStoreNames.contains('rooms')) {
          const roomsStore = db.createObjectStore('rooms', { keyPath: 'id' });
          roomsStore.createIndex('by-updated', 'updatedAt');
        }

        if (!db.objectStoreNames.contains('users')) {
          const usersStore = db.createObjectStore('users', { keyPath: 'id' });
          usersStore.createIndex('by-username', 'username', { unique: true });
        }

        if (!db.objectStoreNames.contains('sessions')) {
          db.createObjectStore('sessions', { keyPath: 'sessionId' });
        }

        if (!db.objectStoreNames.contains('voiceMessages')) {
          const voiceStore = db.createObjectStore('voiceMessages', { keyPath: 'id' });
          voiceStore.createIndex('by-message', 'messageId', { unique: true });
        }

        if (!db.objectStoreNames.contains('preferences')) {
          db.createObjectStore('preferences', { keyPath: 'key' });
        }
      },
    });
  }


  private getDB(): IDBPDatabase<MessengerDB> {
    if (!this.db) {
      throw new Error('Storage not initialized. Call init() first.');
    }
    return this.db;
  }


  async saveMessage(message: Message): Promise<void> {
    const db = this.getDB();
    await db.put('messages', message);
  }


  async saveMessages(messages: Message[]): Promise<void> {
    const db = this.getDB();
    const tx = db.transaction('messages', 'readwrite');
    for (const msg of messages) {
      await tx.store.put(msg);
    }
    await tx.done;
  }


  async getMessages(roomId: string, limit: number = 50): Promise<Message[]> {
    const db = this.getDB();
    const index = db.transaction('messages').store.index('by-room');
    const messages: Message[] = [];
    
    let cursor = await index.openCursor(IDBKeyRange.only(roomId), 'prev');
    let count = 0;
    
    while (cursor && count < limit) {
      messages.unshift(cursor.value);
      cursor = await cursor.continue();
      count++;
    }
    
    return messages;
  }


  async getMessage(messageId: string): Promise<Message | undefined> {
    const db = this.getDB();
    return db.get('messages', messageId);
  }


  async deleteMessage(messageId: string): Promise<void> {
    const db = this.getDB();
    await db.delete('messages', messageId);
  }


  async clearAllMessages(): Promise<void> {
    const db = this.getDB();
    await db.clear('messages');
  }


  async saveRoom(room: Room): Promise<void> {
    const db = this.getDB();
    await db.put('rooms', room);
  }


  async saveRooms(rooms: Room[]): Promise<void> {
    const db = this.getDB();
    const tx = db.transaction('rooms', 'readwrite');
    for (const room of rooms) {
      await tx.store.put(room);
    }
    await tx.done;
  }


  async getRooms(): Promise<Room[]> {
    const db = this.getDB();
    const index = db.transaction('rooms').store.index('by-updated');
    const rooms: Room[] = [];
    
    let cursor = await index.openCursor(null, 'prev');
    while (cursor) {
      rooms.push(cursor.value);
      cursor = await cursor.continue();
    }
    
    return rooms;
  }


  async getRoom(roomId: string): Promise<Room | undefined> {
    const db = this.getDB();
    return db.get('rooms', roomId);
  }


  async deleteRoom(roomId: string): Promise<void> {
    const db = this.getDB();
    await db.delete('rooms', roomId);
  }


  async saveUser(user: User): Promise<void> {
    const db = this.getDB();
    await db.put('users', user);
  }


  async saveUsers(users: User[]): Promise<void> {
    const db = this.getDB();
    const tx = db.transaction('users', 'readwrite');
    for (const user of users) {
      await tx.store.put(user);
    }
    await tx.done;
  }


  async getUser(userId: string): Promise<User | undefined> {
    const db = this.getDB();
    return db.get('users', userId);
  }


  async getUserByUsername(username: string): Promise<User | undefined> {
    const db = this.getDB();
    const index = db.transaction('users').store.index('by-username');
    return index.get(username);
  }


  async saveSession(session: {
    sessionId: string;
    recipientId: string;
    sessionData: string;
    createdAt: number;
    lastUsedAt: number;
  }): Promise<void> {
    const db = this.getDB();
    await db.put('sessions', session);
  }


  async getSession(sessionId: string): Promise<any | undefined> {
    const db = this.getDB();
    return db.get('sessions', sessionId);
  }


  async saveVoiceMessage(voiceMessage: VoiceMessage): Promise<void> {
    const db = this.getDB();
    await db.put('voiceMessages', voiceMessage);
  }


  async getVoiceMessageByMessageId(messageId: string): Promise<VoiceMessage | undefined> {
    const db = this.getDB();
    const index = db.transaction('voiceMessages').store.index('by-message');
    return index.get(messageId);
  }


  async getPreference(key: string, defaultValue: any = null): Promise<any> {
    const db = this.getDB();
    const result = await db.get('preferences', key);
    return result ? result.value : defaultValue;
  }


  async setPreference(key: string, value: any): Promise<void> {
    const db = this.getDB();
    await db.put('preferences', { key, value });
  }


  async deletePreference(key: string): Promise<void> {
    const db = this.getDB();
    await db.delete('preferences', key);
  }


  async clearAllData(): Promise<void> {
    const db = this.getDB();
    const tx = db.transaction(
      ['messages', 'rooms', 'users', 'sessions', 'voiceMessages', 'preferences'],
      'readwrite'
    );
    
    await tx.objectStore('messages').clear();
    await tx.objectStore('rooms').clear();
    await tx.objectStore('users').clear();
    await tx.objectStore('sessions').clear();
    await tx.objectStore('voiceMessages').clear();
    await tx.objectStore('preferences').clear();
    
    await tx.done;
  }


  close(): void {
    if (this.db) {
      this.db.close();
      this.db = null;
    }
  }
}


export const storageService = new StorageService();
export default storageService;
