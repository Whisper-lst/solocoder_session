# Mobile SDK 架构设计文档

## 1. 概述

本文档描述了 Product Manager Mobile SDK 的架构设计，支持 iOS 和 Android 平台。

### 1.1 目标

- 提供与 Web SDK 一致的 API 接口
- 支持自动事件采集（屏幕浏览、点击、应用生命周期等）
- 支持功能标志评估
- 支持离线存储和重试机制
- 提供平台特定的集成方式（iOS: Swift, Android: Kotlin）

### 1.2 技术栈

| 平台 | 语言 | 网络库 | 持久化 |
|------|------|--------|--------|
| iOS | Swift | URLSession | Core Data / UserDefaults |
| Android | Kotlin | OkHttp | Room / SharedPreferences |

---

## 2. 核心架构

### 2.1 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        Application Layer                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │  UIKit/SwiftUI │  │   Jetpack   │  │  Custom UI Code    │ │
│  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    SDK Public API Layer                      │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              ProductManager (Singleton)                   │ │
│  │  - initialize() / configure()                             │ │
│  │  - track() / identify() / group() / alias()              │ │
│  │  - screen() / flush()                                      │ │
│  │  - getFeatureFlag() / getAllFeatureFlags()                │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Core Services Layer                       │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐ │
│  │ EventCollector│ │FeatureFlags  │ │  SessionManagement    │ │
│  │  (自动采集)    │ │   Client      │ │                     │ │
│  └──────────────┘ └──────────────┘ └─────────────────────┘ │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐ │
│  │  Context      │ │   Plugin      │ │  DeviceInfo          │ │
│  │   Manager     │ │   Manager     │ │  Collector           │ │
│  └──────────────┘ └──────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Infrastructure Layer                      │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐ │
│  │   Queue      │ │  Transport    │ │      Storage         │ │
│  │  (事件队列)   │ │  (HTTP传输)   │ │  (持久化存储)        │ │
│  └──────────────┘ └──────────────┘ └─────────────────────┘ │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐ │
│  │   Logger     │ │  Config      │ │      Network         │ │
│  │              │ │   Manager    │ │      Monitor         │ │
│  └──────────────┘ └──────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. 核心模块设计

### 3.1 SDK 核心类

#### iOS (Swift)

```swift
public final class ProductManager {
    public static let shared = ProductManager()
    
    private var isInitialized = false
    private var config: PMConfig?
    private var context: PMContext?
    private var eventQueue: PMEventQueue?
    private var transport: PMTransport?
    private var featureFlagClient: PMFeatureFlagClient?
    
    private init() {}
    
    public func initialize(
        apiKey: String,
        configuration: PMConfig = PMConfig(),
        completion: ((Error?) -> Void)? = nil
    )
    
    public func track(
        eventName: String,
        properties: [String: Any]? = nil,
        timestamp: Date? = nil
    )
    
    public func identify(userId: String, properties: [String: Any]? = nil)
    public func alias(previousId: String, newId: String?)
    public func group(groupId: String, properties: [String: Any]? = nil)
    
    public func screen(
        name: String,
        properties: [String: Any]? = nil
    )
    
    public func flush(completion: (() -> Void)?)
    public func reset()
    
    // Feature Flags
    public func getFeatureFlag(
        key: String,
        defaultValue: PMFeatureFlagValue
    ) -> PMFeatureFlagEvaluation
    
    public func getAllFeatureFlags() -> [String: PMFeatureFlagEvaluation]
}
```

#### Android (Kotlin)

```kotlin
object ProductManager {
    private var isInitialized = false
    private var config: PMConfig? = null
    private var context: PMContext? = null
    private var eventQueue: PMEventQueue? = null
    private var transport: PMTransport? = null
    private var featureFlagClient: PMFeatureFlagClient? = null
    
    fun initialize(
        apiKey: String,
        configuration: PMConfig = PMConfig(),
        completion: ((Exception?) -> Unit)? = null
    )
    
    fun track(
        eventName: String,
        properties: Map<String, Any>? = null,
        timestamp: Date? = null
    )
    
    fun identify(userId: String, properties: Map<String, Any>? = null)
    fun alias(previousId: String, newId: String? = null)
    fun group(groupId: String, properties: Map<String, Any>? = null)
    
    fun screen(
        name: String,
        properties: Map<String, Any>? = null
    )
    
    fun flush(completion: (() -> Unit)? = null)
    fun reset()
    
    fun getFeatureFlag(
        key: String,
        defaultValue: PMFeatureFlagValue
    ): PMFeatureFlagEvaluation
    
    fun getAllFeatureFlags(): Map<String, PMFeatureFlagEvaluation>
}
```

### 3.2 配置类

```swift
// iOS
public struct PMConfig {
    public var apiHost: String = "https://api.productmanager.com"
    public var apiPath: String = "/api/v1"
    
    public var flushInterval: TimeInterval = 10.0
    public var flushAt: Int = 20
    public var maxRetries: Int = 3
    
    public var enableScreenTracking: Bool = true
    public var enableClickTracking: Bool = true
    public var enableLifecycleTracking: Bool = true
    
    public var featureFlags: PMFeatureFlagConfig = .init()
    public var sessionConfig: PMSessionConfig = .init()
    
    public var optOut: Bool = false
    public var anonymizeIP: Bool = false
    public var debug: Bool = false
}

public struct PMFeatureFlagConfig {
    public var enabled: Bool = true
    public var pollingInterval: TimeInterval = 60.0
    public var bootstrapFlags: [String: String] = [:]
}

public struct PMSessionConfig {
    public var sessionTimeout: TimeInterval = 30 * 60.0
    public var cookieExpiration: TimeInterval = 365 * 24 * 60 * 60.0
}
```

### 3.3 事件模型

```swift
// iOS
public struct PMEvent {
    public let eventName: String
    public let eventType: PMEventType
    public let properties: [String: Any]?
    public let userProperties: [String: Any]?
    public let timestamp: Date
    public let screenName: String?
    public let appVersion: String?
    public let buildNumber: String?
}

public enum PMEventType: String, Codable {
    case screen
    case click
    case custom
    case identify
    case alias
    case group
    case lifecycle
    case purchase
    case signUp
    case login
    case logout
}
```

### 3.4 上下文管理

```swift
// iOS
public class PMContext {
    public private(set) var anonymousId: String
    public private(set) var userId: String?
    public private(set) var sessionId: String
    
    public private(set) var userProperties: [String: Any] = [:]
    public private(set) var groupId: String?
    public private(set) var groupProperties: [String: Any] = [:]
    
    public var deviceInfo: PMDeviceInfo { get }
    public var appInfo: PMAppInfo { get }
    public var networkInfo: PMNetworkInfo { get }
}

public struct PMDeviceInfo {
    public let deviceId: String
    public let deviceName: String
    public let deviceModel: String
    public let deviceType: PMDeviceType
    public let osName: String
    public let osVersion: String
    public let screenWidth: CGFloat
    public let screenHeight: CGFloat
    public let language: String
    public let timezone: String
}

public enum PMDeviceType: String, Codable {
    case phone
    case tablet
    case desktop
}

public struct PMAppInfo {
    public let appName: String
    public let appVersion: String
    public let buildNumber: String
    public let bundleId: String
}

public struct PMNetworkInfo {
    public let connectionType: PMNetworkConnectionType
    public let isConnected: Bool
    public let carrier: String?
}

public enum PMNetworkConnectionType: String, Codable {
    case wifi
    case cellular
    case none
}
```

### 3.5 事件队列与持久化

```swift
// iOS
public protocol PMEventQueue {
    func enqueue(event: PMEvent)
    func dequeue(count: Int) -> [PMEvent]
    func getBatch(size: Int) -> [PMEvent]
    
    func markAsSent(ids: [UUID])
    func markAsFailed(ids: [UUID], retry: Bool)
    
    func clear()
    func getStats() -> PMQueueStats
    func isEmpty() -> Bool
}

public struct PMQueueStats {
    public let total: Int
    public let queued: Int
    public let inFlight: Int
    public let failed: Int
}

public protocol PMStorageProvider {
    func save(events: [PMEvent], forKey key: String) throws
    func load(forKey key: String) throws -> [PMEvent]
    func remove(forKey key: String) throws
    
    func saveContext(context: PMContext) throws
    func loadContext() throws -> PMContext?
    
    func saveFeatureFlags(flags: [PMFeatureFlag]) throws
    func loadFeatureFlags() throws -> [PMFeatureFlag]?
}
```

### 3.6 功能标志客户端

```swift
// iOS
public class PMFeatureFlagClient {
    public func evaluate(
        flagKey: String,
        defaultResult: PMFeatureFlagEvaluation?
    ) -> PMFeatureFlagEvaluation
    
    public func getBoolean(
        flagKey: String,
        defaultValue: Bool
    ) -> Bool
    
    public func getString(
        flagKey: String,
        defaultValue: String
    ) -> String
    
    public func getNumber(
        flagKey: String,
        defaultValue: Double
    ) -> Double
    
    public func getJSON<T: Codable>(
        flagKey: String,
        defaultValue: T
    ) -> T
    
    public func getAllEvaluations() -> [String: PMFeatureFlagEvaluation]
    
    public func refresh(completion: ((Error?) -> Void)?)
    public func startPolling(interval: TimeInterval)
    public func stopPolling()
}

public struct PMFeatureFlagEvaluation {
    public let flagKey: String
    public let value: PMFeatureFlagValue
    public let isEnabled: Bool
    public let reason: PMEvaluationReason
    public let variantId: String?
    public let variantName: String?
}

public enum PMEvaluationReason: String, Codable {
    case `default`
    case bootstrap
    case ruleMatch
    case rolloutPercentage
    case flagDisabled
    case flagNotFound
    case sdkNotInitialized
}

public enum PMFeatureFlagValue {
    case bool(Bool)
    case string(String)
    case number(Double)
    case json(Data)
}
```

---

## 4. 自动事件采集

### 4.1 应用生命周期事件

| 事件 | 触发时机 | 属性 |
|------|----------|------|
| `application_installed` | 应用首次安装 | `version`, `build` |
| `application_opened` | 应用进入前台 | `from_background` |
| `application_backgrounded` | 应用进入后台 | `duration_foreground` |
| `application_updated` | 应用版本更新 | `previous_version`, `new_version` |
| `application_crashed` | 应用崩溃 | `error_message`, `stack_trace` |

### 4.2 屏幕追踪

- **iOS**: 使用 `UIViewController` 的 `viewDidAppear` 或 `UIApplicationDelegate` 监控
- **Android**: 使用 `ActivityLifecycleCallbacks` 和 `FragmentLifecycleCallbacks`

### 4.3 点击追踪

- **iOS**: 使用 `UIControl` 的 sendAction 方法 swizzling
- **Android**: 使用 `View.OnClickListener` 包装

---

## 5. 项目结构

### 5.1 iOS SDK 目录结构

```
sdks/mobile/ios/
├── ProductManager/
│   ├── Sources/
│   │   ├── Core/
│   │   │   ├── ProductManager.swift
│   │   │   ├── PMConfig.swift
│   │   │   ├── PMContext.swift
│   │   │   └── PMError.swift
│   │   ├── Events/
│   │   │   ├── PMEvent.swift
│   │   │   ├── PMEventQueue.swift
│   │   │   └── PMEventCollector.swift
│   │   ├── FeatureFlags/
│   │   │   ├── PMFeatureFlag.swift
│   │   │   ├── PMFeatureFlagClient.swift
│   │   │   └── PMFeatureFlagEvaluator.swift
│   │   ├── Network/
│   │   │   ├── PMTransport.swift
│   │   │   ├── PMNetworkMonitor.swift
│   │   │   └── PMRequest.swift
│   │   ├── Storage/
│   │   │   ├── PMStorageProvider.swift
│   │   │   ├── PMUserDefaultsStorage.swift
│   │   │   └── PMCoreDataStorage.swift
│   │   ├── AutoTracking/
│   │   │   ├── PMLifecycleTracker.swift
│   │   │   ├── PMScreenTracker.swift
│   │   │   └── PMClickTracker.swift
│   │   └── Utils/
│   │       ├── PMUUID.swift
│   │       ├── PMLogger.swift
│   │       └── PMDateFormatter.swift
│   └── ProductManager.h
├── Tests/
│   ├── PMEventQueueTests.swift
│   ├── PMFeatureFlagEvaluatorTests.swift
│   └── PMContextTests.swift
├── Package.swift
├── ProductManager.podspec
└── README.md
```

### 5.2 Android SDK 目录结构

```
sdks/mobile/android/
├── productmanager/
│   ├── src/
│   │   ├── main/
│   │   │   ├── java/com/productmanager/sdk/
│   │   │   │   ├── ProductManager.kt
│   │   │   │   ├── config/
│   │   │   │   │   ├── PMConfig.kt
│   │   │   │   │   └── PMFeatureFlagConfig.kt
│   │   │   │   ├── context/
│   │   │   │   │   ├── PMContext.kt
│   │   │   │   │   ├── PMDeviceInfo.kt
│   │   │   │   │   └── PMAppInfo.kt
│   │   │   │   ├── events/
│   │   │   │   │   ├── PMEvent.kt
│   │   │   │   │   ├── PMEventQueue.kt
│   │   │   │   │   └── PMEventCollector.kt
│   │   │   │   ├── featureflags/
│   │   │   │   │   ├── PMFeatureFlag.kt
│   │   │   │   │   ├── PMFeatureFlagClient.kt
│   │   │   │   │   └── PMFeatureFlagEvaluator.kt
│   │   │   │   ├── network/
│   │   │   │   │   ├── PMTransport.kt
│   │   │   │   │   ├── PMNetworkMonitor.kt
│   │   │   │   │   └── PMApiService.kt
│   │   │   │   ├── storage/
│   │   │   │   │   ├── PMStorageProvider.kt
│   │   │   │   │   ├── PMSharedPrefsStorage.kt
│   │   │   │   │   └── PMRoomStorage.kt
│   │   │   │   ├── autotracking/
│   │   │   │   │   ├── PMLifecycleTracker.kt
│   │   │   │   │   ├── PMScreenTracker.kt
│   │   │   │   │   └── PMClickTracker.kt
│   │   │   │   └── utils/
│   │   │   │       ├── PMUUID.kt
│   │   │   │       ├── PMLogger.kt
│   │   │   │       └── PMExtensions.kt
│   │   │   └── res/
│   │   └── test/
│   │       └── java/com/productmanager/sdk/
│   │           ├── PMEventQueueTest.kt
│   │           ├── PMFeatureFlagEvaluatorTest.kt
│   │           └── PMContextTest.kt
│   ├── build.gradle.kts
│   └── consumer-rules.pro
├── build.gradle.kts
├── settings.gradle.kts
├── gradle.properties
└── README.md
```

---

## 6. API 接口对比

### 6.1 基础使用

**iOS**
```swift
ProductManager.shared.initialize(apiKey: "pm_your_key_here")
ProductManager.shared.track(eventName: "button_click", properties: ["button_id": "submit"])
ProductManager.shared.identify(userId: "user_123", properties: ["name": "John", "email": "john@example.com"])
ProductManager.shared.screen(name: "Home", properties: ["source": "deep_link"])
```

**Android**
```kotlin
ProductManager.initialize(apiKey = "pm_your_key_here")
ProductManager.track(eventName = "button_click", properties = mapOf("button_id" to "submit"))
ProductManager.identify(userId = "user_123", properties = mapOf("name" to "John", "email" to "john@example.com"))
ProductManager.screen(name = "Home", properties = mapOf("source" to "deep_link"))
```

**Web**
```javascript
import { init, getSDK } from '@product-manager/sdk';

init({ api_key: 'pm_your_key_here' });
const sdk = getSDK();

sdk.track('button_click', { button_id: 'submit' });
sdk.identify('user_123', { name: 'John', email: 'john@example.com' });
sdk.page({ title: 'Home' });
```

### 6.2 功能标志

**iOS**
```swift
let isNewFeatureEnabled = ProductManager.shared.getFeatureFlag(
    key: "new_checkout_flow",
    defaultValue: .bool(false)
)

if isNewFeatureEnabled.isEnabled {
    // 使用新功能
}

// 便捷方法
let flagValue = ProductManager.shared.getBoolean(
    flagKey: "new_checkout_flow",
    defaultValue: false
)
```

**Android**
```kotlin
val isNewFeatureEnabled = ProductManager.getFeatureFlag(
    key = "new_checkout_flow",
    defaultValue = PMFeatureFlagValue.Bool(false)
)

if (isNewFeatureEnabled.isEnabled) {
    // 使用新功能
}

// 便捷方法
val flagValue = ProductManager.getBoolean(
    flagKey = "new_checkout_flow",
    defaultValue = false
)
```

**Web**
```javascript
const sdk = getSDK();
const isNewFeatureEnabled = sdk.getBooleanFlag('new_checkout_flow', false);

if (isNewFeatureEnabled) {
    // 使用新功能
}
```

---

## 7. 关键设计决策

### 7.1 单例模式

所有平台都使用单例模式，因为：
- 简化 API 使用
- 统一管理全局状态
- 避免重复初始化

### 7.2 事件批处理

- **批处理大小**: 默认 20 个事件
- **刷新间隔**: 默认 10 秒
- **应用退出时**: 强制刷新

### 7.3 离线存储

- **iOS**: UserDefaults (简单数据) + Core Data (事件队列)
- **Android**: SharedPreferences (简单数据) + Room (事件队列)

### 7.4 功能标志缓存

- 本地缓存过期时间: 5 分钟
- 后台轮询: 默认 60 秒
- 支持启动时引导加载 (Bootstrap)

### 7.5 错误处理策略

| 错误类型 | 处理方式 |
|----------|----------|
| 网络错误 | 指数退避重试 (最多 3 次) |
| 服务器 5xx | 重试 |
| 服务器 4xx | 记录错误，不重试 |
| 存储空间不足 | 丢弃最旧的事件 |

---

## 8. 下一步计划

1. **实现 iOS SDK 核心**
   - 基础 SDK 框架
   - 事件队列和持久化
   - 网络传输

2. **实现 Android SDK 核心**
   - 与 iOS 对称的 API
   - 使用协程处理异步

3. **自动事件采集**
   - 生命周期追踪
   - 屏幕追踪
   - 点击追踪

4. **功能标志**
   - 完整的评估逻辑
   - 轮询机制

5. **发布准备**
   - CocoaPods 发布 (iOS)
   - Maven Central 发布 (Android)
   - 文档和示例代码
