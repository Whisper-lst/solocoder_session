# E2E Messenger - 端到端加密即时通讯软件

一款基于 **JavaScript + TypeScript + Python** 构建的端到端加密即时通讯软件，具有无数据泄露、无痕传输、抗审查性强的特点。

## ✨ 核心特性

- **端到端加密 (E2EE)**：基于 Signal 协议的加密方案，消息只有发送方和接收方能够解密
- **前向安全**：即使某个密钥泄露，也无法解密之前的消息
- **无痕传输**：支持临时消息，自动过期删除
- **抗审查**：基于 Matrix 协议风格的去中心化通信架构
- **群聊功能**：支持创建群聊和多人会话
- **语音留言**：支持发送语音消息

## 🛠️ 技术栈

### 后端
- **框架**: FastAPI (Python)
- **数据库**: SQLAlchemy 2.0 + SQLite (支持 PostgreSQL)
- **认证**: JWT (JSON Web Token)
- **加密**: cryptography + bcrypt
- **异步支持**: async/await

### 前端
- **语言**: TypeScript
- **构建工具**: Vite
- **存储**: IndexedDB (idb)
- **HTTP 客户端**: Axios
- **加密**: @libsignal/protocol

## 📁 项目结构

```
e2e-messenger/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   ├── auth.py        # 认证 API
│   │   │   ├── users.py       # 用户管理 API
│   │   │   ├── rooms.py       # 聊天室 API
│   │   │   ├── messages.py    # 消息 API
│   │   │   ├── keys.py        # 密钥管理 API
│   │   │   └── sync.py        # 同步 API
│   │   ├── core/              # 核心模块
│   │   │   ├── config.py      # 配置管理
│   │   │   ├── database.py    # 数据库连接
│   │   │   └── security.py    # 安全工具
│   │   ├── models/            # 数据模型
│   │   │   ├── user.py        # 用户模型
│   │   │   ├── room.py        # 聊天室模型
│   │   │   ├── message.py     # 消息模型
│   │   │   ├── keys.py        # 密钥模型
│   │   │   └── schemas.py     # Pydantic 模式
│   │   └── main.py            # 应用入口
│   ├── requirements.txt       # Python 依赖
│   ├── .env.example           # 环境变量示例
│   └── run.py                 # 启动脚本
│
├── frontend/                   # TypeScript 前端
│   ├── src/
│   │   ├── api/               # API 客户端
│   │   │   ├── client.ts      # Axios 客户端
│   │   │   ├── auth.ts        # 认证 API
│   │   │   ├── rooms.ts       # 聊天室 API
│   │   │   ├── messages.ts    # 消息 API
│   │   │   ├── keys.ts        # 密钥 API
│   │   │   └── sync.ts        # 同步 API
│   │   ├── crypto/            # 加密模块
│   │   │   └── encryption.ts  # E2E 加密实现
│   │   ├── models/            # 类型定义
│   │   │   └── types.ts       # TypeScript 类型
│   │   ├── utils/             # 工具函数
│   │   │   └── storage.ts     # IndexedDB 存储
│   │   └── main.ts            # 应用入口
│   ├── index.html             # HTML 入口
│   ├── package.json           # NPM 依赖
│   ├── tsconfig.json          # TypeScript 配置
│   └── vite.config.ts         # Vite 配置
│
└── shared/                     # 共享代码
    └── types/
        └── index.ts           # 共享类型定义
```

## 🚀 快速开始

### 环境要求
- Python 3.10+
- Node.js 18+
- npm 或 yarn

### 后端安装

1. 进入后端目录：
```bash
cd backend
```

2. 创建虚拟环境：
```bash
python -m venv venv
```

3. 激活虚拟环境：
```bash
# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

4. 安装依赖：
```bash
pip install -r requirements.txt
```

5. 配置环境变量：
```bash
copy .env.example .env
# 编辑 .env 文件，修改 SECRET_KEY 等配置
```

6. 启动后端服务：
```bash
python run.py
```

后端服务将在 `http://localhost:8000` 启动。

- API 文档: `http://localhost:8000/docs`
- 健康检查: `http://localhost:8000/health`

### 前端安装

1. 进入前端目录：
```bash
cd frontend
```

2. 安装依赖：
```bash
npm install
```

3. 启动开发服务器：
```bash
npm run dev
```

前端应用将在 `http://localhost:3000` 启动。

## 🔐 安全特性

### 端到端加密流程

1. **密钥生成**：用户登录时生成身份密钥、预签名密钥和一次性预密钥
2. **密钥交换**：使用 Diffie-Hellman 密钥交换协议
3. **会话建立**：基于 Signal 协议建立加密会话
4. **消息加密**：使用 AES-GCM 加密消息内容
5. **前向安全**：每次消息使用不同的消息密钥

### 数据保护

- **本地存储**：敏感数据使用 IndexedDB 加密存储
- **传输安全**：所有 API 通信支持 HTTPS
- **无痕模式**：支持临时消息，自动过期删除
- **无数据泄露**：服务器无法解密任何消息内容

## 📡 API 概述

### 认证 API
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `GET /api/v1/auth/me` - 获取当前用户
- `POST /api/v1/auth/logout` - 用户登出

### 聊天室 API
- `POST /api/v1/rooms` - 创建聊天室
- `GET /api/v1/rooms` - 获取我的聊天室
- `GET /api/v1/rooms/{room_id}` - 获取聊天室详情
- `POST /api/v1/rooms/{room_id}/join` - 加入聊天室
- `POST /api/v1/rooms/{room_id}/leave` - 离开聊天室
- `POST /api/v1/rooms/{room_id}/invite/{user_id}` - 邀请用户

### 消息 API
- `POST /api/v1/messages` - 发送消息
- `GET /api/v1/messages/room/{room_id}` - 获取聊天室消息
- `PUT /api/v1/messages/{message_id}` - 编辑消息
- `DELETE /api/v1/messages/{message_id}` - 删除消息

### 密钥管理 API
- `POST /api/v1/keys/upload` - 上传设备密钥
- `GET /api/v1/keys/count` - 获取密钥数量
- `GET /api/v1/keys/claim/{user_id}` - 获取用户密钥包

## 🛡️ 隐私保护

1. **无数据泄露**：服务器只存储加密后的消息内容
2. **抗审查**：支持 Matrix 协议风格的去中心化通信
3. **无痕传输**：临时消息自动删除，不留痕迹
4. **前向安全**：即使密钥泄露，历史消息仍安全

## 🔧 开发说明

### 后端开发
- 使用 SQLAlchemy 2.0 异步 ORM
- 所有 API 路由使用异步处理
- 数据库默认使用 SQLite，可切换到 PostgreSQL

### 前端开发
- 使用 Vite 作为构建工具
- 支持热模块替换 (HMR)
- 使用 IndexedDB 进行本地数据缓存

## 📄 许可证

本项目仅供学习和研究使用。

## ⚠️ 免责声明

这是一个开发中的项目，请勿在生产环境中使用。加密实现需要经过专业安全审计后才能用于敏感数据保护。

---

**E2E Messenger** - 保护您的通信隐私 🔒
