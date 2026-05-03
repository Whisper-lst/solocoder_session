import { storageService } from './utils/storage';
import { e2eEncryption } from './crypto/encryption';
import { authAPI } from './api/auth';
import { syncAPI } from './api/sync';
import { keysAPI } from './api/keys';
import type { User, Token, InitialSyncResponse } from './models/types';


class E2EMessenger {
  private currentUser: User | null = null;
  private isInitialized: boolean = false;
  private nextBatch: string | null = null;


  async init(): Promise<void> {
    if (this.isInitialized) return;

    console.log('E2E Messenger 初始化中...');

    await storageService.init();
    console.log('IndexedDB 存储初始化完成');

    const token = authAPI.getToken();
    if (token) {
      try {
        const user = await authAPI.getCurrentUser();
        this.currentUser = user;
        console.log(`已登录用户: ${user.username}`);

        if (!e2eEncryption.isInitialized()) {
          await this.setupEncryption();
        }

        await this.startSync();
      } catch (error) {
        console.warn('Token 验证失败，需要重新登录:', error);
        authAPI.clearToken();
      }
    }

    this.isInitialized = true;
    console.log('E2E Messenger 初始化完成');
    this.renderApp();
  }


  private async setupEncryption(): Promise<void> {
    console.log('设置端到端加密...');

    const keyCounts = await keysAPI.getKeyCounts();
    
    if (keyCounts.identityKeys === 0 || keyCounts.signedPreKeys === 0) {
      console.log('生成新的设备密钥...');
      const deviceKeys = await e2eEncryption.generateDeviceKeys();
      
      await keysAPI.uploadKeys({
        identityKey: {
          publicKey: deviceKeys.identityKeyPair.publicKey,
        },
        signedPreKey: {
          keyId: deviceKeys.signedPreKey.keyId,
          publicKey: deviceKeys.signedPreKey.keyPair.publicKey,
          signature: deviceKeys.signedPreKey.signature,
        },
        oneTimePreKeys: deviceKeys.oneTimePreKeys.map(otpk => ({
          keyId: otpk.keyId,
          publicKey: otpk.keyPair.publicKey,
        })),
      });
      
      console.log('设备密钥已上传');
    } else {
      console.log('使用现有的设备密钥');
    }

    if (keyCounts.oneTimePreKeys < 5) {
      console.log('补充一次性预密钥...');
      const newKeys = await e2eEncryption.generateMoreOneTimePreKeys(10 - keyCounts.oneTimePreKeys);
      
      await keysAPI.uploadOneTimePreKeys(
        newKeys.map(otpk => ({
          keyId: otpk.keyId,
          publicKey: otpk.keyPair.publicKey,
        }))
      );
      
      console.log('一次性预密钥已补充');
    }
  }


  private async startSync(): Promise<void> {
    try {
      const syncData = await syncAPI.initialSync();
      this.nextBatch = syncData.nextBatch;
      
      await this.handleInitialSync(syncData);
      
      this.startLongPolling();
    } catch (error) {
      console.error('初始同步失败:', error);
    }
  }


  private async handleInitialSync(data: InitialSyncResponse): Promise<void> {
    console.log(`处理初始同步: ${data.rooms.length} 个聊天室`);
    
    if (data.user) {
      await storageService.saveUser({
        ...data.user,
        createdAt: new Date(),
        updatedAt: new Date(),
        isActive: true,
        isVerified: true,
      });
    }

    for (const roomData of data.rooms) {
      const room = {
        id: roomData.id,
        roomType: roomData.roomType,
        name: roomData.name,
        description: roomData.description,
        avatarUrl: roomData.avatarUrl,
        isEncrypted: roomData.isEncrypted,
        encryptionAlgorithm: 'megolm.v1',
        creatorId: '',
        isPublic: false,
        joinRule: 'invite',
        createdAt: new Date(roomData.createdAt),
        updatedAt: new Date(roomData.updatedAt),
        memberCount: roomData.memberCount,
      };
      
      await storageService.saveRoom(room);
    }
  }


  private async startLongPolling(): Promise<void> {
    if (!this.nextBatch) return;

    const poll = async () => {
      try {
        const response = await syncAPI.sync({
          since: this.nextBatch,
          timeout: 30000,
        });

        this.nextBatch = response.nextBatch;
        await this.handleSyncUpdate(response);

        setTimeout(poll, 1000);
      } catch (error) {
        console.error('长轮询错误:', error);
        setTimeout(poll, 5000);
      }
    };

    poll();
  }


  private async handleSyncUpdate(response: any): Promise<void> {
    const joinRooms = response.rooms?.join || {};
    
    for (const [roomId, roomData] of Object.entries(joinRooms)) {
      const timeline = (roomData as any).timeline;
      const events = timeline?.events || [];
      
      for (const event of events) {
        if (event.type === 'm.room.message') {
          const message = {
            id: event.event_id || crypto.randomUUID(),
            eventId: event.event_id,
            roomId: roomId,
            senderId: event.sender,
            messageType: event.content?.msgtype || 'text',
            status: 'sent' as const,
            content: event.content?.body,
            encryptedContent: event.content?.encrypted ? event.content?.ciphertext : undefined,
            encryptionInfo: undefined,
            isEncrypted: event.content?.encrypted || false,
            isEdited: false,
            isDeleted: false,
            isEphemeral: false,
            createdAt: new Date(event.origin_server_ts ? event.origin_server_ts / 1000 : Date.now()),
            updatedAt: new Date(),
          };
          
          await storageService.saveMessage(message);
          console.log('收到新消息:', message.id);
        }
      }
    }

    this.renderApp();
  }


  async register(username: string, password: string, email?: string, displayName?: string): Promise<User> {
    const user = await authAPI.register({
      username,
      password,
      email,
      displayName: displayName || username,
    });

    return user;
  }


  async login(username: string, password: string): Promise<Token> {
    const token = await authAPI.login({ username, password });
    
    authAPI.setToken(token.accessToken);
    this.currentUser = token.user;

    await this.setupEncryption();
    await this.startSync();

    this.renderApp();
    
    return token;
  }


  async logout(): Promise<void> {
    try {
      await authAPI.logout();
    } catch (error) {
      console.warn('Logout API call failed:', error);
    }

    authAPI.clearToken();
    await storageService.clearAllData();
    await e2eEncryption.clearAllData();
    
    this.currentUser = null;
    this.nextBatch = null;

    this.renderApp();
  }


  getCurrentUser(): User | null {
    return this.currentUser;
  }


  isAuthenticated(): boolean {
    return this.currentUser !== null && authAPI.isAuthenticated();
  }


  private renderApp(): void {
    const app = document.getElementById('app');
    if (!app) return;

    if (!this.isAuthenticated()) {
      this.renderLoginPage(app);
    } else {
      this.renderChatPage(app);
    }
  }


  private renderLoginPage(app: HTMLElement): void {
    app.innerHTML = `
      <div style="
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 20px;
      ">
        <div style="
          width: 100%;
          max-width: 400px;
          background: rgba(255, 255, 255, 0.05);
          border-radius: 16px;
          padding: 40px;
          backdrop-filter: blur(10px);
          border: 1px solid rgba(255, 255, 255, 0.1);
        ">
          <div style="text-align: center; margin-bottom: 30px;">
            <div style="
              width: 64px;
              height: 64px;
              background: linear-gradient(135deg, #00ff88, #00cc6a);
              border-radius: 50%;
              margin: 0 auto 16px;
              display: flex;
              align-items: center;
              justify-content: center;
            ">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              </svg>
            </div>
            <h1 style="color: white; margin: 0; font-size: 24px; font-weight: 600;">E2E Messenger</h1>
            <p style="color: rgba(255, 255, 255, 0.6); margin: 8px 0 0 0; font-size: 14px;">安全、私密的即时通讯</p>
          </div>

          <form id="authForm" style="display: flex; flex-direction: column; gap: 16px;">
            <div style="display: flex; gap: 8px; margin-bottom: 8px;">
              <button type="button" id="loginTab" style="
                flex: 1;
                padding: 12px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 500;
                cursor: pointer;
                background: #00ff88;
                color: #1a1a2e;
              ">登录</button>
              <button type="button" id="registerTab" style="
                flex: 1;
                padding: 12px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 500;
                cursor: pointer;
                background: rgba(255, 255, 255, 0.1);
                color: white;
              ">注册</button>
            </div>

            <div>
              <label style="display: block; color: rgba(255, 255, 255, 0.8); font-size: 14px; margin-bottom: 6px;">用户名</label>
              <input type="text" id="username" required style="
                width: 100%;
                padding: 12px 16px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                color: white;
                font-size: 14px;
                outline: none;
                transition: border-color 0.2s;
              " placeholder="输入用户名">
            </div>

            <div>
              <label style="display: block; color: rgba(255, 255, 255, 0.8); font-size: 14px; margin-bottom: 6px;">密码</label>
              <input type="password" id="password" required style="
                width: 100%;
                padding: 12px 16px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                color: white;
                font-size: 14px;
                outline: none;
              " placeholder="输入密码">
            </div>

            <div id="emailField" style="display: none;">
              <label style="display: block; color: rgba(255, 255, 255, 0.8); font-size: 14px; margin-bottom: 6px;">邮箱 (可选)</label>
              <input type="email" id="email" style="
                width: 100%;
                padding: 12px 16px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                color: white;
                font-size: 14px;
                outline: none;
              " placeholder="输入邮箱">
            </div>

            <div id="errorMessage" style="
              display: none;
              padding: 12px;
              background: rgba(255, 107, 107, 0.1);
              border: 1px solid rgba(255, 107, 107, 0.3);
              border-radius: 8px;
              color: #ff6b6b;
              font-size: 14px;
            "></div>

            <button type="submit" id="submitBtn" style="
              width: 100%;
              padding: 14px;
              background: linear-gradient(135deg, #00ff88, #00cc6a);
              border: none;
              border-radius: 8px;
              color: #1a1a2e;
              font-size: 16px;
              font-weight: 600;
              cursor: pointer;
              transition: transform 0.2s, box-shadow 0.2s;
            ">登录</button>
          </form>

          <div style="
            margin-top: 24px;
            padding-top: 24px;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
            text-align: center;
          ">
            <div style="display: inline-flex; align-items: center; gap: 6px; color: rgba(255, 255, 255, 0.5); font-size: 12px;">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              </svg>
              端到端加密保护您的隐私
            </div>
          </div>
        </div>
      </div>
    `;

    this.setupAuthForm();
  }


  private setupAuthForm(): void {
    const form = document.getElementById('authForm') as HTMLFormElement;
    const loginTab = document.getElementById('loginTab') as HTMLButtonElement;
    const registerTab = document.getElementById('registerTab') as HTMLButtonElement;
    const emailField = document.getElementById('emailField');
    const submitBtn = document.getElementById('submitBtn') as HTMLButtonElement;
    const errorMessage = document.getElementById('errorMessage') as HTMLElement;

    let isLoginMode = true;

    loginTab.addEventListener('click', () => {
      isLoginMode = true;
      loginTab.style.background = '#00ff88';
      loginTab.style.color = '#1a1a2e';
      registerTab.style.background = 'rgba(255, 255, 255, 0.1)';
      registerTab.style.color = 'white';
      emailField!.style.display = 'none';
      submitBtn!.textContent = '登录';
      errorMessage!.style.display = 'none';
    });

    registerTab.addEventListener('click', () => {
      isLoginMode = false;
      registerTab.style.background = '#00ff88';
      registerTab.style.color = '#1a1a2e';
      loginTab.style.background = 'rgba(255, 255, 255, 0.1)';
      loginTab.style.color = 'white';
      emailField!.style.display = 'block';
      submitBtn!.textContent = '注册';
      errorMessage!.style.display = 'none';
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      
      const username = (document.getElementById('username') as HTMLInputElement).value;
      const password = (document.getElementById('password') as HTMLInputElement).value;
      const emailInput = document.getElementById('email') as HTMLInputElement;
      const email = emailInput?.value || undefined;

      submitBtn.disabled = true;
      submitBtn.textContent = isLoginMode ? '登录中...' : '注册中...';
      errorMessage.style.display = 'none';

      try {
        if (isLoginMode) {
          await this.login(username, password);
        } else {
          await this.register(username, password, email);
          await this.login(username, password);
        }
      } catch (error: any) {
        console.error('Auth error:', error);
        errorMessage.textContent = error.response?.data?.detail || error.message || '操作失败，请重试';
        errorMessage.style.display = 'block';
        submitBtn.disabled = false;
        submitBtn.textContent = isLoginMode ? '登录' : '注册';
      }
    });
  }


  private renderChatPage(app: HTMLElement): void {
    const user = this.currentUser;
    
    app.innerHTML = `
      <div style="
        display: flex;
        height: 100vh;
        background: #1a1a2e;
      ">
        <div style="
          width: 320px;
          background: rgba(255, 255, 255, 0.02);
          border-right: 1px solid rgba(255, 255, 255, 0.1);
          display: flex;
          flex-direction: column;
        ">
          <div style="
            padding: 20px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            display: flex;
            align-items: center;
            justify-content: space-between;
          ">
            <div style="display: flex; align-items: center; gap: 12px;">
              <div style="
                width: 40px;
                height: 40px;
                background: linear-gradient(135deg, #00ff88, #00cc6a);
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                color: #1a1a2e;
                font-weight: 600;
                font-size: 16px;
              ">
                ${(user?.displayName || user?.username || 'U').charAt(0).toUpperCase()}
              </div>
              <div>
                <div style="color: white; font-weight: 500; font-size: 14px;">${user?.displayName || user?.username}</div>
                <div style="display: flex; align-items: center; gap: 4px; margin-top: 2px;">
                  <div style="width: 6px; height: 6px; background: #00ff88; border-radius: 50%;"></div>
                  <span style="color: rgba(255, 255, 255, 0.5); font-size: 12px;">在线</span>
                </div>
              </div>
            </div>
            <button id="logoutBtn" style="
              padding: 8px 12px;
              background: rgba(255, 107, 107, 0.1);
              border: none;
              border-radius: 6px;
              color: #ff6b6b;
              font-size: 12px;
              cursor: pointer;
              transition: background 0.2s;
            ">退出登录</button>
          </div>

          <div style="padding: 12px 16px;">
            <div style="
              display: flex;
              gap: 8px;
              background: rgba(255, 255, 255, 0.05);
              border: 1px solid rgba(255, 255, 255, 0.1);
              border-radius: 8px;
              padding: 10px 14px;
              align-items: center;
            ">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.5)" stroke-width="2">
                <circle cx="11" cy="11" r="8"/>
                <path d="m21 21-4.35-4.35"/>
              </svg>
              <input type="text" id="searchInput" placeholder="搜索聊天室..." style="
                flex: 1;
                background: transparent;
                border: none;
                color: white;
                font-size: 14px;
                outline: none;
              ">
            </div>
          </div>

          <div style="padding: 0 16px 12px;">
            <button id="newChatBtn" style="
              width: 100%;
              padding: 10px;
              background: rgba(0, 255, 136, 0.1);
              border: 1px solid rgba(0, 255, 136, 0.3);
              border-radius: 8px;
              color: #00ff88;
              font-size: 14px;
              cursor: pointer;
              display: flex;
              align-items: center;
              justify-content: center;
              gap: 8px;
              transition: background 0.2s;
            ">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 5v14M5 12h14"/>
              </svg>
              新建聊天
            </button>
          </div>

          <div id="roomsList" style="flex: 1; overflow-y: auto; padding: 0 8px;">
            <div style="
              text-align: center;
              padding: 40px 20px;
              color: rgba(255, 255, 255, 0.3);
            ">
              <p>暂无聊天室</p>
              <p style="font-size: 12px; margin-top: 8px;">点击上方按钮创建新聊天</p>
            </div>
          </div>
        </div>

        <div style="
          flex: 1;
          display: flex;
          flex-direction: column;
        ">
          <div id="chatHeader" style="
            padding: 20px 24px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            display: flex;
            align-items: center;
            justify-content: space-between;
          ">
            <div style="display: flex; align-items: center; gap: 12px;">
              <div style="
                width: 44px;
                height: 44px;
                background: rgba(255, 255, 255, 0.1);
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
              ">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.5)" stroke-width="2">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                </svg>
              </div>
              <div>
                <div style="color: white; font-weight: 500; font-size: 16px;">选择一个聊天室</div>
                <div style="color: rgba(255, 255, 255, 0.5); font-size: 12px; margin-top: 2px;">从左侧列表选择或创建新聊天</div>
              </div>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
              <div style="display: inline-flex; align-items: center; gap: 4px; padding: 6px 12px; background: rgba(0, 255, 136, 0.1); border-radius: 20px;">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#00ff88" stroke-width="2">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                </svg>
                <span style="color: #00ff88; font-size: 12px;">端到端加密</span>
              </div>
            </div>
          </div>

          <div id="messagesContainer" style="
            flex: 1;
            overflow-y: auto;
            padding: 24px;
            display: flex;
            flex-direction: column;
            gap: 16px;
          ">
            <div style="
              text-align: center;
              padding: 60px 20px;
              color: rgba(255, 255, 255, 0.3);
            ">
              <div style="
                width: 80px;
                height: 80px;
                background: rgba(255, 255, 255, 0.05);
                border-radius: 50%;
                margin: 0 auto 20px;
                display: flex;
                align-items: center;
                justify-content: center;
              ">
                <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.3)" stroke-width="2">
                  <path d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 0 1-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"/>
                </svg>
              </div>
              <p style="font-size: 16px; margin-bottom: 8px;">开始对话</p>
              <p style="font-size: 12px;">选择左侧的聊天室或创建新聊天来开始</p>
            </div>
          </div>

          <div id="inputArea" style="
            padding: 16px 24px 24px;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
          ">
            <div style="
              display: flex;
              gap: 12px;
              align-items: flex-end;
            ">
              <button id="voiceBtn" style="
                width: 44px;
                height: 44px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
                transition: background 0.2s;
                flex-shrink: 0;
              " title="语音留言">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.7)" stroke-width="2">
                  <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                  <line x1="12" y1="19" x2="12" y2="23"/>
                  <line x1="8" y1="23" x2="16" y2="23"/>
                </svg>
              </button>
              <div style="
                flex: 1;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 24px;
                padding: 12px 20px;
                display: flex;
                align-items: center;
                gap: 12px;
              ">
                <input type="text" id="messageInput" placeholder="输入消息..." style="
                  flex: 1;
                  background: transparent;
                  border: none;
                  color: white;
                  font-size: 14px;
                  outline: none;
                ">
                <div style="display: flex; align-items: center; gap: 8px;">
                  <span style="color: rgba(255, 255, 255, 0.3); font-size: 12px;">端到端加密</span>
                  <button id="sendBtn" style="
                    width: 36px;
                    height: 36px;
                    background: linear-gradient(135deg, #00ff88, #00cc6a);
                    border: none;
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    cursor: pointer;
                    transition: transform 0.2s;
                  ">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="#1a1a2e" stroke="none">
                      <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/>
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    this.setupChatPage();
  }


  private async setupChatPage(): void {
    const logoutBtn = document.getElementById('logoutBtn');
    logoutBtn?.addEventListener('click', async () => {
      await this.logout();
    });

    const newChatBtn = document.getElementById('newChatBtn');
    newChatBtn?.addEventListener('click', () => {
      this.showNewChatModal();
    });

    await this.loadRooms();
  }


  private async loadRooms(): Promise<void> {
    const rooms = await storageService.getRooms();
    const roomsList = document.getElementById('roomsList');
    
    if (!roomsList) return;

    if (rooms.length === 0) {
      roomsList.innerHTML = `
        <div style="
          text-align: center;
          padding: 40px 20px;
          color: rgba(255, 255, 255, 0.3);
        ">
          <p>暂无聊天室</p>
          <p style="font-size: 12px; margin-top: 8px;">点击上方按钮创建新聊天</p>
        </div>
      `;
      return;
    }

    roomsList.innerHTML = rooms.map(room => `
      <div class="room-item" data-room-id="${room.id}" style="
        display: flex;
        padding: 12px;
        border-radius: 8px;
        cursor: pointer;
        transition: background 0.2s;
        margin-bottom: 4px;
      ">
        <div style="
          width: 48px;
          height: 48px;
          background: ${room.roomType === 'direct' ? 'linear-gradient(135deg, #667eea, #764ba2)' : 'linear-gradient(135deg, #f093fb, #f5576c)'};
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: 600;
          font-size: 18px;
          flex-shrink: 0;
        ">
          ${room.roomType === 'direct' ? '👤' : '👥'}
        </div>
        <div style="flex: 1; margin-left: 12px; min-width: 0;">
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="color: white; font-weight: 500; font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
              ${room.name || (room.roomType === 'direct' ? '私聊' : '群聊')}
            </div>
            <div style="color: rgba(255, 255, 255, 0.4); font-size: 11px; flex-shrink: 0; margin-left: 8px;">
              ${this.formatTime(room.updatedAt)}
            </div>
          </div>
          <div style="color: rgba(255, 255, 255, 0.5); font-size: 12px; margin-top: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
            ${room.isEncrypted ? '🔒 端到端加密' : ''}
          </div>
        </div>
      </div>
    `).join('');

    document.querySelectorAll('.room-item').forEach(item => {
      item.addEventListener('click', async () => {
        const roomId = item.getAttribute('data-room-id');
        if (roomId) {
          await this.selectRoom(roomId);
        }
      });
    });
  }


  private async selectRoom(roomId: string): Promise<void> {
    const room = await storageService.getRoom(roomId);
    if (!room) return;

    const chatHeader = document.getElementById('chatHeader');
    if (chatHeader) {
      chatHeader.innerHTML = `
        <div style="display: flex; align-items: center; gap: 12px;">
          <div style="
            width: 44px;
            height: 44px;
            background: ${room.roomType === 'direct' ? 'linear-gradient(135deg, #667eea, #764ba2)' : 'linear-gradient(135deg, #f093fb, #f5576c)'};
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 20px;
          ">
            ${room.roomType === 'direct' ? '👤' : '👥'}
          </div>
          <div>
            <div style="color: white; font-weight: 500; font-size: 16px;">${room.name || (room.roomType === 'direct' ? '私聊' : '群聊')}</div>
            <div style="color: rgba(255, 255, 255, 0.5); font-size: 12px; margin-top: 2px;">${room.memberCount} 位成员</div>
          </div>
        </div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <div style="display: inline-flex; align-items: center; gap: 4px; padding: 6px 12px; background: rgba(0, 255, 136, 0.1); border-radius: 20px;">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#00ff88" stroke-width="2">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
            <span style="color: #00ff88; font-size: 12px;">端到端加密</span>
          </div>
        </div>
      `;
    }

    await this.loadMessages(roomId);
    this.setupMessageInput(roomId);
  }


  private async loadMessages(roomId: string): Promise<void> {
    const messages = await storageService.getMessages(roomId, 100);
    const container = document.getElementById('messagesContainer');
    
    if (!container) return;

    if (messages.length === 0) {
      container.innerHTML = `
        <div style="
          text-align: center;
          padding: 60px 20px;
          color: rgba(255, 255, 255, 0.3);
        ">
          <p style="font-size: 14px;">暂无消息</p>
          <p style="font-size: 12px; margin-top: 8px;">发送第一条消息开始对话</p>
        </div>
      `;
      return;
    }

    const user = this.currentUser;
    container.innerHTML = messages.map(msg => {
      const isOwn = msg.senderId === user?.id;
      
      return `
        <div style="
          display: flex;
          justify-content: ${isOwn ? 'flex-end' : 'flex-start'};
        ">
          <div style="
            max-width: 70%;
            display: flex;
            flex-direction: column;
            align-items: ${isOwn ? 'flex-end' : 'flex-start'};
          ">
            <div style="
              padding: 12px 16px;
              border-radius: ${isOwn ? '18px 18px 4px 18px' : '18px 18px 18px 4px'};
              background: ${isOwn ? 'linear-gradient(135deg, #00ff88, #00cc6a)' : 'rgba(255, 255, 255, 0.1)'};
              color: ${isOwn ? '#1a1a2e' : 'white'};
              font-size: 14px;
              line-height: 1.5;
              word-break: break-word;
            ">
              ${msg.isEncrypted ? `
                <div style="display: flex; align-items: center; gap: 4px; margin-bottom: 4px; opacity: 0.7; font-size: 11px;">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                  </svg>
                  已加密
                </div>
              ` : ''}
              ${msg.content || (msg.isEncrypted ? '[加密消息]' : '')}
            </div>
            <div style="
              margin-top: 4px;
              font-size: 11px;
              color: rgba(255, 255, 255, 0.4);
              display: flex;
              align-items: center;
              gap: 4px;
            ">
              ${this.formatTime(msg.createdAt)}
              ${isOwn ? this.getMessageStatusIcon(msg.status) : ''}
            </div>
          </div>
        </div>
      `;
    }).join('');

    container.scrollTop = container.scrollHeight;
  }


  private getMessageStatusIcon(status: string): string {
    switch (status) {
      case 'read':
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="#00ff88" stroke="none"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41L9 16.17z"/><path d="M5 16.17L0.83 12l-1.42 1.41L5 19 17 7l-1.41-1.41L5 16.17z"/></svg>';
      case 'delivered':
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="rgba(255,255,255,0.5)" stroke="none"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41L9 16.17z"/></svg>';
      case 'sent':
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="rgba(255,255,255,0.3)" stroke="none"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41L9 16.17z"/></svg>';
      default:
        return '';
    }
  }


  private formatTime(date: Date): string {
    const now = new Date();
    const d = new Date(date);
    const isToday = d.toDateString() === now.toDateString();
    
    if (isToday) {
      return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    }
    
    const diffDays = Math.floor((now.getTime() - d.getTime()) / (1000 * 60 * 60 * 24));
    if (diffDays === 1) {
      return '昨天';
    } else if (diffDays < 7) {
      const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
      return weekdays[d.getDay()];
    } else {
      return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' });
    }
  }


  private setupMessageInput(roomId: string): void {
    const messageInput = document.getElementById('messageInput') as HTMLInputElement;
    const sendBtn = document.getElementById('sendBtn');

    if (!messageInput || !sendBtn) return;

    const sendMessage = async () => {
      const content = messageInput.value.trim();
      if (!content) return;

      messageInput.value = '';

      try {
        const message = {
          id: crypto.randomUUID(),
          roomId,
          senderId: this.currentUser?.id || '',
          messageType: 'text' as const,
          status: 'sending' as const,
          content,
          isEncrypted: false,
          isEdited: false,
          isDeleted: false,
          isEphemeral: false,
          createdAt: new Date(),
          updatedAt: new Date(),
        };

        await storageService.saveMessage(message);
        await this.selectRoom(roomId);
      } catch (error) {
        console.error('发送消息失败:', error);
      }
    };

    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });
  }


  private showNewChatModal(): void {
    const modal = document.createElement('div');
    modal.id = 'newChatModal';
    modal.innerHTML = `
      <div style="
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.6);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 1000;
      ">
        <div style="
          background: #1a1a2e;
          border-radius: 16px;
          padding: 32px;
          width: 100%;
          max-width: 400px;
          border: 1px solid rgba(255, 255, 255, 0.1);
        ">
          <h2 style="color: white; margin: 0 0 24px 0; font-size: 20px;">新建聊天</h2>
          
          <div style="display: flex; gap: 8px; margin-bottom: 20px;">
            <button type="button" id="directChatTab" style="
              flex: 1;
              padding: 10px;
              border: none;
              border-radius: 8px;
              font-size: 14px;
              cursor: pointer;
              background: #00ff88;
              color: #1a1a2e;
            ">私聊</button>
            <button type="button" id="groupChatTab" style="
              flex: 1;
              padding: 10px;
              border: none;
              border-radius: 8px;
              font-size: 14px;
              cursor: pointer;
              background: rgba(255, 255, 255, 0.1);
              color: white;
            ">群聊</button>
          </div>

          <div id="directChatForm">
            <div style="margin-bottom: 16px;">
              <label style="display: block; color: rgba(255, 255, 255, 0.8); font-size: 14px; margin-bottom: 8px;">用户 ID</label>
              <input type="text" id="userIdInput" placeholder="输入用户 ID" style="
                width: 100%;
                padding: 12px 16px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                color: white;
                font-size: 14px;
                outline: none;
              ">
            </div>
          </div>

          <div id="groupChatForm" style="display: none;">
            <div style="margin-bottom: 16px;">
              <label style="display: block; color: rgba(255, 255, 255, 0.8); font-size: 14px; margin-bottom: 8px;">群聊名称</label>
              <input type="text" id="groupNameInput" placeholder="输入群聊名称" style="
                width: 100%;
                padding: 12px 16px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                color: white;
                font-size: 14px;
                outline: none;
              ">
            </div>
            <div style="margin-bottom: 16px;">
              <label style="display: block; color: rgba(255, 255, 255, 0.8); font-size: 14px; margin-bottom: 8px;">成员 ID (每行一个)</label>
              <textarea id="memberIdsInput" placeholder="输入成员 ID，每行一个" rows="4" style="
                width: 100%;
                padding: 12px 16px;
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                color: white;
                font-size: 14px;
                outline: none;
                resize: none;
                font-family: inherit;
              "></textarea>
            </div>
          </div>

          <div style="display: flex; gap: 12px; margin-top: 24px;">
            <button type="button" id="cancelBtn" style="
              flex: 1;
              padding: 12px;
              background: rgba(255, 255, 255, 0.1);
              border: none;
              border-radius: 8px;
              color: white;
              font-size: 14px;
              cursor: pointer;
            ">取消</button>
            <button type="button" id="createBtn" style="
              flex: 1;
              padding: 12px;
              background: linear-gradient(135deg, #00ff88, #00cc6a);
              border: none;
              border-radius: 8px;
              color: #1a1a2e;
              font-size: 14px;
              font-weight: 600;
              cursor: pointer;
            ">创建</button>
          </div>
        </div>
      </div>
    `;

    document.body.appendChild(modal);

    let isDirectMode = true;
    const directTab = document.getElementById('directChatTab');
    const groupTab = document.getElementById('groupChatTab');
    const directForm = document.getElementById('directChatForm');
    const groupForm = document.getElementById('groupChatForm');
    const cancelBtn = document.getElementById('cancelBtn');
    const createBtn = document.getElementById('createBtn');

    directTab?.addEventListener('click', () => {
      isDirectMode = true;
      directTab.style.background = '#00ff88';
      directTab.style.color = '#1a1a2e';
      groupTab!.style.background = 'rgba(255, 255, 255, 0.1)';
      groupTab!.style.color = 'white';
      directForm!.style.display = 'block';
      groupForm!.style.display = 'none';
    });

    groupTab?.addEventListener('click', () => {
      isDirectMode = false;
      groupTab!.style.background = '#00ff88';
      groupTab!.style.color = '#1a1a2e';
      directTab!.style.background = 'rgba(255, 255, 255, 0.1)';
      directTab!.style.color = 'white';
      groupForm!.style.display = 'block';
      directForm!.style.display = 'none';
    });

    cancelBtn?.addEventListener('click', () => {
      modal.remove();
    });

    createBtn?.addEventListener('click', async () => {
      try {
        const { roomsAPI } = await import('./api/rooms');
        
        if (isDirectMode) {
          const userId = (document.getElementById('userIdInput') as HTMLInputElement).value.trim();
          if (!userId) {
            alert('请输入用户 ID');
            return;
          }
          
          await roomsAPI.createDirectChat(userId);
        } else {
          const groupName = (document.getElementById('groupNameInput') as HTMLInputElement).value.trim();
          const memberIdsText = (document.getElementById('memberIdsInput') as HTMLTextAreaElement).value.trim();
          
          if (!groupName) {
            alert('请输入群聊名称');
            return;
          }
          
          const memberIds = memberIdsText.split('\n').map(id => id.trim()).filter(id => id);
          if (memberIds.length === 0) {
            alert('请至少输入一个成员 ID');
            return;
          }
          
          await roomsAPI.createGroupChat(groupName, memberIds);
        }

        modal.remove();
        await this.loadRooms();
      } catch (error: any) {
        console.error('创建聊天室失败:', error);
        alert(error.response?.data?.detail || '创建失败，请重试');
      }
    });
  }
}


const messenger = new E2EMessenger();
messenger.init().catch(console.error);


export default messenger;
