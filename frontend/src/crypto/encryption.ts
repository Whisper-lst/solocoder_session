import { v4 as uuidv4 } from 'uuid';
import type { KeyBundle, EncryptedMessage } from '@/models/types';


export interface EncryptionSession {
  sessionId: string;
  recipientId: string;
  sessionData: string;
  createdAt: number;
  lastUsedAt: number;
}


export interface DeviceKeys {
  identityKeyPair: SerializableKeyPair;
  signedPreKey: SignedPreKey;
  oneTimePreKeys: OneTimePreKey[];
}


export interface SerializableKeyPair {
  publicKey: string;
  privateKey: string;
}


export interface KeyPair {
  publicKey: CryptoKey;
  privateKey: CryptoKey;
}


export interface SignedPreKey {
  keyId: string;
  keyPair: SerializableKeyPair;
  signature: string;
}


export interface OneTimePreKey {
  keyId: string;
  keyPair: SerializableKeyPair;
}


export interface SessionData {
  type: 'outbound' | 'inbound';
  sessionId: string;
  recipientId: string;
  localIdentityKey: string;
  remoteIdentityKey: string;
  remoteSignedPreKey: string;
  remoteOneTimePreKey?: string;
  ephemeralPublicKey: string;
  chainKey: string;
  chainIndex: number;
  messageKeys: Array<{
    index: number;
    direction: 'send' | 'receive';
    key: string;
    timestamp: number;
  }>;
}


export interface EncryptedPayload {
  version: string;
  ciphertext: string;
  nonce: string;
  ephemeralPublicKey: string;
  sessionId: string;
  keyIndex: number;
}


const CURVE = 'P-256';
const HKDF_INFO_BASE = 'E2E_MESSENGER';


export class E2EEncryption {
  private identityKeyPair: KeyPair | null = null;
  private identityKeyPairSerialized: SerializableKeyPair | null = null;
  private signedPreKey: SignedPreKey | null = null;
  private oneTimePreKeys: Map<string, OneTimePreKey> = new Map();
  private sessions: Map<string, EncryptionSession> = new Map();
  private storageKey = 'e2e_encryption_data_v2';


  constructor() {
    this.loadFromStorage();
  }


  private async loadFromStorage(): Promise<void> {
    try {
      const stored = localStorage.getItem(this.storageKey);
      if (stored) {
        const data = JSON.parse(stored);
        
        if (data.identityKeyPairSerialized) {
          this.identityKeyPairSerialized = data.identityKeyPairSerialized;
        }
        
        this.signedPreKey = data.signedPreKey || null;
        
        if (data.oneTimePreKeys) {
          this.oneTimePreKeys = new Map(Object.entries(data.oneTimePreKeys));
        }
        
        if (data.sessions) {
          this.sessions = new Map(Object.entries(data.sessions));
        }
      }
    } catch (error) {
      console.error('Failed to load encryption data from storage:', error);
    }
  }


  private async saveToStorage(): Promise<void> {
    try {
      const data = {
        identityKeyPairSerialized: this.identityKeyPairSerialized,
        signedPreKey: this.signedPreKey,
        oneTimePreKeys: Object.fromEntries(this.oneTimePreKeys),
        sessions: Object.fromEntries(this.sessions),
      };
      localStorage.setItem(this.storageKey, JSON.stringify(data));
    } catch (error) {
      console.error('Failed to save encryption data to storage:', error);
    }
  }


  private arrayBufferToBase64(buffer: ArrayBuffer): string {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
  }


  private base64ToArrayBuffer(base64: string): ArrayBuffer {
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes.buffer;
  }


  private stringToArrayBuffer(str: string): ArrayBuffer {
    const encoder = new TextEncoder();
    return encoder.encode(str);
  }


  private arrayBufferToString(buffer: ArrayBuffer): string {
    const decoder = new TextDecoder();
    return decoder.decode(buffer);
  }


  private async generateECDHKeyPair(): Promise<KeyPair> {
    const keyPair = await crypto.subtle.generateKey(
      {
        name: 'ECDH',
        namedCurve: CURVE,
      },
      true,
      ['deriveKey', 'deriveBits']
    );

    return keyPair as KeyPair;
  }


  private async serializeKeyPair(keyPair: KeyPair): Promise<SerializableKeyPair> {
    const publicKey = await crypto.subtle.exportKey('spki', keyPair.publicKey);
    const privateKey = await crypto.subtle.exportKey('pkcs8', keyPair.privateKey);

    return {
      publicKey: this.arrayBufferToBase64(publicKey),
      privateKey: this.arrayBufferToBase64(privateKey),
    };
  }


  private async deserializePublicKey(publicKeyBase64: string): Promise<CryptoKey> {
    const publicKeyData = this.base64ToArrayBuffer(publicKeyBase64);

    return crypto.subtle.importKey(
      'spki',
      publicKeyData,
      { name: 'ECDH', namedCurve: CURVE },
      true,
      []
    );
  }


  private async computeSharedSecret(
    privateKey: CryptoKey,
    publicKey: CryptoKey
  ): Promise<ArrayBuffer> {
    return crypto.subtle.deriveBits(
      {
        name: 'ECDH',
        public: publicKey,
      },
      privateKey,
      256
    );
  }


  private async hkdfDerive(
    ikm: ArrayBuffer,
    salt: ArrayBuffer,
    info: string,
    length: number
  ): Promise<ArrayBuffer> {
    const ikmKey = await crypto.subtle.importKey(
      'raw',
      ikm,
      { name: 'HKDF' },
      false,
      ['deriveBits']
    );

    return crypto.subtle.deriveBits(
      {
        name: 'HKDF',
        hash: 'SHA-256',
        salt: salt,
        info: this.stringToArrayBuffer(info),
      },
      ikmKey,
      length * 8
    );
  }


  private async deriveChainKey(sharedSecret: ArrayBuffer): Promise<string> {
    const salt = new Uint8Array(32);
    const derivedBits = await this.hkdfDerive(
      sharedSecret,
      salt,
      `${HKDF_INFO_BASE}_CHAIN`,
      32
    );

    return this.arrayBufferToBase64(derivedBits);
  }


  private async deriveMessageKey(
    chainKey: string,
    index: number
  ): Promise<{ messageKey: string; nextChainKey: string }> {
    const chainKeyBuffer = this.base64ToArrayBuffer(chainKey);
    const salt = new Uint8Array(32);

    const messageKeyMaterial = await this.hkdfDerive(
      chainKeyBuffer,
      salt,
      `${HKDF_INFO_BASE}_MESSAGE_${index}`,
      64
    );

    const messageKeyBytes = new Uint8Array(messageKeyMaterial.slice(0, 32));
    const nextChainKeyBytes = new Uint8Array(messageKeyMaterial.slice(32, 64));

    return {
      messageKey: this.arrayBufferToBase64(messageKeyBytes.buffer),
      nextChainKey: this.arrayBufferToBase64(nextChainKeyBytes.buffer),
    };
  }


  private async aesEncrypt(
    plaintext: string,
    key: CryptoKey
  ): Promise<{ ciphertext: string; nonce: string }> {
    const nonce = crypto.getRandomValues(new Uint8Array(12));
    const plaintextBuffer = this.stringToArrayBuffer(plaintext);

    const ciphertextBuffer = await crypto.subtle.encrypt(
      {
        name: 'AES-GCM',
        iv: nonce,
      },
      key,
      plaintextBuffer
    );

    return {
      ciphertext: this.arrayBufferToBase64(ciphertextBuffer),
      nonce: this.arrayBufferToBase64(nonce),
    };
  }


  private async aesDecrypt(
    ciphertext: string,
    nonce: string,
    key: CryptoKey
  ): Promise<string> {
    const ciphertextBuffer = this.base64ToArrayBuffer(ciphertext);
    const nonceBuffer = this.base64ToArrayBuffer(nonce);

    const plaintextBuffer = await crypto.subtle.decrypt(
      {
        name: 'AES-GCM',
        iv: nonceBuffer,
      },
      key,
      ciphertextBuffer
    );

    return this.arrayBufferToString(plaintextBuffer);
  }


  async generateDeviceKeys(): Promise<DeviceKeys> {
    this.identityKeyPair = await this.generateECDHKeyPair();
    this.identityKeyPairSerialized = await this.serializeKeyPair(this.identityKeyPair);

    const preKeyPair = await this.generateECDHKeyPair();
    const preKeySerialized = await this.serializeKeyPair(preKeyPair);
    const preKeyId = uuidv4();

    this.signedPreKey = {
      keyId: preKeyId,
      keyPair: preKeySerialized,
      signature: '',
    };

    const oneTimePreKeys: OneTimePreKey[] = [];
    for (let i = 0; i < 10; i++) {
      const otpkPair = await this.generateECDHKeyPair();
      const otpkSerialized = await this.serializeKeyPair(otpkPair);
      const otpk: OneTimePreKey = {
        keyId: uuidv4(),
        keyPair: otpkSerialized,
      };
      oneTimePreKeys.push(otpk);
      this.oneTimePreKeys.set(otpk.keyId, otpk);
    }

    await this.saveToStorage();

    return {
      identityKeyPair: this.identityKeyPairSerialized,
      signedPreKey: this.signedPreKey,
      oneTimePreKeys,
    };
  }


  getIdentityPublicKey(): string | null {
    return this.identityKeyPairSerialized?.publicKey || null;
  }


  getSignedPreKey(): SignedPreKey | null {
    return this.signedPreKey;
  }


  getUnusedOneTimePreKeys(): OneTimePreKey[] {
    return Array.from(this.oneTimePreKeys.values());
  }


  async createOutboundSession(keyBundle: KeyBundle): Promise<string> {
    if (!this.identityKeyPair) {
      if (this.identityKeyPairSerialized) {
        const pubKey = await this.deserializePublicKey(this.identityKeyPairSerialized.publicKey);
        const privKeyData = this.base64ToArrayBuffer(this.identityKeyPairSerialized.privateKey);
        const privKey = await crypto.subtle.importKey(
          'pkcs8',
          privKeyData,
          { name: 'ECDH', namedCurve: CURVE },
          true,
          ['deriveKey', 'deriveBits']
        );
        this.identityKeyPair = { publicKey: pubKey, privateKey: privKey };
      } else {
        throw new Error('Identity key pair not initialized. Call generateDeviceKeys() first.');
      }
    }

    const sessionId = uuidv4();

    const ephemeralKeyPair = await this.generateECDHKeyPair();
    const ephemeralSerialized = await this.serializeKeyPair(ephemeralKeyPair);

    const remoteSignedPreKey = await this.deserializePublicKey(keyBundle.signedPreKey.publicKey);

    const sharedSecret = await this.computeSharedSecret(
      this.identityKeyPair.privateKey,
      remoteSignedPreKey
    );

    const chainKey = await this.deriveChainKey(sharedSecret);

    const sessionData: SessionData = {
      type: 'outbound',
      sessionId,
      recipientId: keyBundle.userId,
      localIdentityKey: this.identityKeyPairSerialized!.publicKey,
      remoteIdentityKey: keyBundle.identityKey,
      remoteSignedPreKey: keyBundle.signedPreKey.publicKey,
      remoteOneTimePreKey: keyBundle.oneTimePreKey?.publicKey,
      ephemeralPublicKey: ephemeralSerialized.publicKey,
      chainKey,
      chainIndex: 0,
      messageKeys: [],
    };

    const session: EncryptionSession = {
      sessionId,
      recipientId: keyBundle.userId,
      sessionData: JSON.stringify(sessionData),
      createdAt: Date.now(),
      lastUsedAt: Date.now(),
    };

    this.sessions.set(`${keyBundle.userId}:${sessionId}`, session);
    await this.saveToStorage();

    return sessionId;
  }


  async encrypt(
    recipientId: string,
    plaintext: string
  ): Promise<{ ciphertext: string; sessionId: string }> {
    const sessions = this.getSessionsForRecipient(recipientId);

    if (sessions.length === 0) {
      throw new Error('No session found for recipient. Please establish a session first.');
    }

    const session = sessions[sessions.length - 1];
    const sessionData: SessionData = JSON.parse(session.sessionData);

    const { messageKey, nextChainKey } = await this.deriveMessageKey(
      sessionData.chainKey,
      sessionData.chainIndex
    );

    const messageKeyBuffer = this.base64ToArrayBuffer(messageKey);
    const aesKey = await crypto.subtle.importKey(
      'raw',
      messageKeyBuffer,
      { name: 'AES-GCM' },
      true,
      ['encrypt', 'decrypt']
    );

    const { ciphertext, nonce } = await this.aesEncrypt(plaintext, aesKey);

    const encryptedPayload: EncryptedPayload = {
      version: '1.0',
      ciphertext,
      nonce,
      ephemeralPublicKey: sessionData.ephemeralPublicKey,
      sessionId: session.sessionId,
      keyIndex: sessionData.chainIndex,
    };

    sessionData.chainKey = nextChainKey;
    sessionData.chainIndex += 1;
    sessionData.messageKeys.push({
      index: sessionData.chainIndex - 1,
      direction: 'send',
      key: messageKey,
      timestamp: Date.now(),
    });

    session.sessionData = JSON.stringify(sessionData);
    session.lastUsedAt = Date.now();

    await this.saveToStorage();

    const finalCiphertext = this.arrayBufferToBase64(
      this.stringToArrayBuffer(JSON.stringify(encryptedPayload))
    );

    return {
      ciphertext: finalCiphertext,
      sessionId: session.sessionId,
    };
  }


  async decrypt(
    senderId: string,
    ciphertext: string,
    sessionId?: string
  ): Promise<string> {
    const sessions = this.getSessionsForRecipient(senderId);

    if (sessions.length === 0) {
      throw new Error('No session found for sender. Please establish a session first.');
    }

    let session = sessions[sessions.length - 1];
    if (sessionId) {
      const foundSession = sessions.find((s) => s.sessionId === sessionId);
      if (foundSession) {
        session = foundSession;
      }
    }

    const sessionData: SessionData = JSON.parse(session.sessionData);

    let encryptedPayload: EncryptedPayload;
    try {
      const payloadBuffer = this.base64ToArrayBuffer(ciphertext);
      const payloadString = this.arrayBufferToString(payloadBuffer);
      encryptedPayload = JSON.parse(payloadString);
    } catch (error) {
      throw new Error('Failed to parse encrypted payload. Invalid format.');
    }

    const { messageKey, nextChainKey } = await this.deriveMessageKey(
      sessionData.chainKey,
      encryptedPayload.keyIndex
    );

    const messageKeyBuffer = this.base64ToArrayBuffer(messageKey);
    const aesKey = await crypto.subtle.importKey(
      'raw',
      messageKeyBuffer,
      { name: 'AES-GCM' },
      true,
      ['encrypt', 'decrypt']
    );

    try {
      const plaintext = await this.aesDecrypt(
        encryptedPayload.ciphertext,
        encryptedPayload.nonce,
        aesKey
      );

      sessionData.chainKey = nextChainKey;
      sessionData.chainIndex = encryptedPayload.keyIndex + 1;
      sessionData.messageKeys.push({
        index: encryptedPayload.keyIndex,
        direction: 'receive',
        key: messageKey,
        timestamp: Date.now(),
      });

      session.sessionData = JSON.stringify(sessionData);
      session.lastUsedAt = Date.now();

      await this.saveToStorage();

      return plaintext;
    } catch (error) {
      throw new Error('Decryption failed. Invalid key or corrupted data.');
    }
  }


  getSessionsForRecipient(recipientId: string): EncryptionSession[] {
    const sessions: EncryptionSession[] = [];
    this.sessions.forEach((session, key) => {
      if (key.startsWith(`${recipientId}:`)) {
        sessions.push(session);
      }
    });
    return sessions.sort((a, b) => a.lastUsedAt - b.lastUsedAt);
  }


  hasSession(recipientId: string): boolean {
    return this.getSessionsForRecipient(recipientId).length > 0;
  }


  isInitialized(): boolean {
    return this.identityKeyPairSerialized !== null;
  }


  async clearAllData(): Promise<void> {
    this.identityKeyPair = null;
    this.identityKeyPairSerialized = null;
    this.signedPreKey = null;
    this.oneTimePreKeys.clear();
    this.sessions.clear();
    localStorage.removeItem(this.storageKey);
  }


  markOneTimePreKeyAsUsed(keyId: string): void {
    this.oneTimePreKeys.delete(keyId);
    this.saveToStorage();
  }


  async generateMoreOneTimePreKeys(count: number = 5): Promise<OneTimePreKey[]> {
    const newPreKeys: OneTimePreKey[] = [];
    for (let i = 0; i < count; i++) {
      const otpkPair = await this.generateECDHKeyPair();
      const otpkSerialized = await this.serializeKeyPair(otpkPair);
      const otpk: OneTimePreKey = {
        keyId: uuidv4(),
        keyPair: otpkSerialized,
      };
      newPreKeys.push(otpk);
      this.oneTimePreKeys.set(otpk.keyId, otpk);
    }
    await this.saveToStorage();
    return newPreKeys;
  }


  async encryptSimple(plaintext: string): Promise<string> {
    const key = await crypto.subtle.generateKey(
      { name: 'AES-GCM', length: 256 },
      true,
      ['encrypt', 'decrypt']
    );

    const nonce = crypto.getRandomValues(new Uint8Array(12));
    const plaintextBuffer = this.stringToArrayBuffer(plaintext);

    const ciphertextBuffer = await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: nonce },
      key,
      plaintextBuffer
    );

    const exportedKey = await crypto.subtle.exportKey('raw', key);

    const result = {
      key: this.arrayBufferToBase64(exportedKey),
      nonce: this.arrayBufferToBase64(nonce),
      ciphertext: this.arrayBufferToBase64(ciphertextBuffer),
    };

    return this.arrayBufferToBase64(
      this.stringToArrayBuffer(JSON.stringify(result))
    );
  }


  async decryptSimple(encryptedData: string): Promise<string> {
    const encryptedBuffer = this.base64ToArrayBuffer(encryptedData);
    const encryptedString = this.arrayBufferToString(encryptedBuffer);
    const { key, nonce, ciphertext } = JSON.parse(encryptedString);

    const keyBuffer = this.base64ToArrayBuffer(key);
    const nonceBuffer = this.base64ToArrayBuffer(nonce);
    const ciphertextBuffer = this.base64ToArrayBuffer(ciphertext);

    const importedKey = await crypto.subtle.importKey(
      'raw',
      keyBuffer,
      { name: 'AES-GCM' },
      true,
      ['encrypt', 'decrypt']
    );

    const plaintextBuffer = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: nonceBuffer },
      importedKey,
      ciphertextBuffer
    );

    return this.arrayBufferToString(plaintextBuffer);
  }
}


export const e2eEncryption = new E2EEncryption();
export default e2eEncryption;
