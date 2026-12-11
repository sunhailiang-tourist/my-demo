<template>
  <div id="app">
    <Login v-if="!isLoggedIn" @login-success="handleLoginSuccess" />
    <div v-else class="main-content">
      <Navigation @select-menu="handleSelectMenu" />
      <Home v-if="currentPage === 'home'" />
      <!-- <PetInfo v-else-if="currentPage === 'pet'" /> -->
      <UserManagement v-else-if="currentPage === 'user'" />
      <AdoptionApplication v-else-if="currentPage === 'application'" />
      <AdoptionStatus v-else-if="currentPage === 'adoption'" />
      <BiddingPanel
       v-else-if="currentPage === 'biddingPanel'"
        :remaining-time="remainingTime"
        :is-connected="isConnected"
        :announcement-msg="announcementMsg"
        :is-bidding="isBidding"
        @bid="handleBid"
        @announcement-closed="onAnnouncementClosed"
      />
    </div>
    <router-view />
  </div>
</template>

<script>
import Login from './components/Login.vue';
import Navigation from './components/Navigation.vue';
import Home from './components/Home.vue';
// import PetInfo from './components/PetInfo.vue';
import UserManagement from './components/UserManagement.vue';
import AdoptionApplication from './components/AdoptionApplication.vue';
import AdoptionStatus from './components/AdoptionStatus.vue';
import BiddingPanel from './components/BiddingPanel.vue';

export default {
  name: 'App',
  components: {
    Login,
    Navigation,
    Home,
    // PetInfo,
    UserManagement,
    AdoptionApplication,
    AdoptionStatus,
    BiddingPanel,
  },
  data() {
    return {
      isLoggedIn: false,
      currentPage: 'home',

      // ===== 投标状态 =====
      remainingTime: 0,
      isConnected: false,
      isBidding: false,
      announcementMsg: '',

      // SharedWorker 实例
      sharedWorker: null,
      // 降级时使用的普通 SSE
      eventSource: null,

      // 降级标志
      usingWorker: false,
      usingFallback: false,

      // 心跳超时检测
      lastMessageTime: Date.now(),
      heartbeatTimer: null,

       timeSyncTimer: null,//5分钟校准定时器

      // 接口地址
      syncTimeUrl: 'http://localhost:3000/api/bidding/123/server-time',
      bidSubmitUrl: 'http://localhost:3000/api/bidding/123/submit',
    };
  },
  watch: {
    remainingTime(newVal) {
      if (newVal === 0) {
        console.log('倒计时结束，执行额外操作');
        // 例如：播放提示音、记录日志等

        console.log('[App] 投标已截止，清理资源', data);

        // 1. 清除所有定时器
        if (this.heartbeatTimer) {
          clearInterval(this.heartbeatTimer);
          this.heartbeatTimer = null;
        }
        if (this.timeSyncTimer) {
          clearInterval(this.timeSyncTimer);
          this.timeSyncTimer = null;
        }

        // 2. 断开连接
        if (this.usingWorker && this.sharedWorker) {
          // 通知 Worker 停止推送
          this.sharedWorker.port.postMessage({ type: 'stop' });
          // 关闭端口
          this.sharedWorker.port.close();
          this.sharedWorker = null;
        } else if (this.eventSource) {
          this.eventSource.close();
          this.eventSource = null;
        }

        this.isConnected = false;

        // 3. 执行原有的业务逻辑（跳转等）
        // 例如：this.$router.push('/result');
      }
    }
},
  mounted() {
    document.addEventListener('visibilitychange', this.handleVisibilityChange);
    // 初始化连接
    this.initConnection();
    // 首次同步时间
   this.timeSyncTimer = setInterval(() => {
    // 只在页面可见时执行，避免后台无谓请求（可选）
    // if (document.visibilityState === 'visible') {
      this.syncServerTime();
    // }
  }, 5 * 60 * 1000);
    // 启动心跳检测
    this.heartbeatTimer = setInterval(() => {
      const gap = Date.now() - this.lastMessageTime;
      if (gap > 30000 && this.isConnected) {
        console.warn('[App] 心跳超时，主动重连');
        this.isConnected = false;
        if (this.usingWorker) {
          // 重新注册 Worker
          this.sharedWorker?.port.postMessage({ type: 'register' });
        } else {
          this.eventSource?.close();
          this.connectFallbackSSE();
        }
      }
    }, 10000);
  },
  beforeDestroy() {
    document.removeEventListener('visibilitychange', this.handleVisibilityChange);
    if (this.sharedWorker) {
      this.sharedWorker.port.postMessage({ type: 'unregister' });
      this.sharedWorker.port.close();
      this.sharedWorker = null;
    }
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
    if (this.heartbeatTimer) clearInterval(this.heartbeatTimer);

    // 清除定时器
    if (this.timeSyncTimer) {
      clearInterval(this.timeSyncTimer);
      this.timeSyncTimer = null;
    }
  },
  methods: {
    // ========== 登录和菜单 ==========
    handleLoginSuccess() { this.isLoggedIn = true; },
    handleSelectMenu(page) { this.currentPage = page; },

    // ========== 初始化连接（优先 SharedWorker） ==========
    initConnection() {
      // 如果浏览器不支持 SharedWorker，直接降级
      if (typeof SharedWorker === 'undefined') {
        console.warn('[App] 浏览器不支持 SharedWorker，使用普通 SSE');
        this.useFallback();
        return;
      }

      try {
        this.sharedWorker = new SharedWorker('/shared-worker.js');
        this.usingWorker = true;
        this.usingFallback = false;

        // 监听 Worker 消息
        this.sharedWorker.port.onmessage = (event) => {
          this.lastMessageTime = Date.now();
          const data = event.data;

          // 同步缓存数据（首次连接或重连）
          if (data.type === 'sync') {
            if (data.data.time !== undefined) {
              this.remainingTime = data.data.time;
            }
            if (data.data.announcement) {
              this.announcementMsg = data.data.announcement.msg || '';
            }
            this.isConnected = true;
            console.log('[App] Worker 同步数据成功');
            return;
          }

          // 实时推送
          if (data.type === 'time') {
            this.remainingTime = data.value;
            this.isConnected = true;
          } else if (data.type === 'announcement') {
            this.announcementMsg = data.msg || '';
            if (data.status === 'closed') {
              this.onAnnouncementClosed(data);
            }
          } else if (data.type === 'error') {
            this.isConnected = false;
            console.error('[App] Worker 错误:', data.msg);
          }
        };

        this.sharedWorker.port.start();
        this.sharedWorker.port.postMessage({ type: 'register' });

        // 超时检测：3 秒后如果还没收到任何数据，认为 Worker 可能卡死，降级
        setTimeout(() => {
          if (!this.isConnected && this.usingWorker) {
            console.warn('[App] Worker 超时无响应，降级为普通 SSE');
            this.switchToFallback();
          }
        }, 3000);

      } catch (err) {
        console.error('[App] SharedWorker 初始化失败，降级:', err);
        this.useFallback();
      }
    },

    // ========== 降级到普通 SSE ==========
    useFallback() {
      this.usingWorker = false;
      this.usingFallback = true;
      this.connectFallbackSSE();
    },

    switchToFallback() {
      if (this.sharedWorker) {
        this.sharedWorker.port.postMessage({ type: 'unregister' });
        this.sharedWorker.port.close();
        this.sharedWorker = null;
      }
      this.usingWorker = false;
      this.usingFallback = true;
      this.connectFallbackSSE();
    },

    connectFallbackSSE() {
      if (this.eventSource) {
        this.eventSource.close();
        this.eventSource = null;
      }
      console.log('[App] 使用普通 SSE 连接');
      const sseUrl = 'http://localhost:3000/api/bidding-stream/123';
      this.eventSource = new EventSource(sseUrl);

      this.eventSource.onopen = () => {
        this.isConnected = true;
        this.lastMessageTime = Date.now();
        console.log('[App] SSE 连接成功');
      };

      this.eventSource.onmessage = (event) => {
        this.lastMessageTime = Date.now();
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'time') {
            this.remainingTime = data.value;
            this.isConnected = true;
          } else if (data.type === 'announcement') {
            this.announcementMsg = data.msg || '';
            if (data.status === 'closed') {
              this.onAnnouncementClosed(data);
            }
          }
        } catch (e) {
          console.warn('[App] 解析失败', e);
        }
      };

      this.eventSource.onerror = (error) => {
        console.error('[App] SSE 异常', error);
        this.isConnected = false;
        this.eventSource?.close();
        // 自动重连（指数退避已在外部心跳中触发）
        setTimeout(() => {
          if (!this.isConnected) this.connectFallbackSSE();
        }, 3000);
      };
    },

    // ========== 页面可见性变化 ==========
    handleVisibilityChange() {
      if (document.visibilityState === 'visible') {
        console.log('[App] 页面可见，校准时间');
        this.syncServerTime();
        if (!this.isConnected) {
          if (this.usingWorker) {
            this.sharedWorker?.port.postMessage({ type: 'register' });
          } else {
            this.connectFallbackSSE();
          }
        } else {
          this.lastMessageTime = Date.now(); // 刷新心跳
        }
      }
    },

    // ========== 同步服务器时间 ==========
    syncServerTime() {
       console.log('00')
      fetch(`${this.syncTimeUrl}?_=${Date.now()}`)
        .then(r => r.json())
        .then(data => {
          if (data.deadline) {
            const now = Date.now();
            this.remainingTime = Math.max(0, Math.floor((data.deadline - now) / 1000));
            console.log('[App] 时间校准:', this.remainingTime);
          }
        })
        .catch(err => console.warn('[App] 同步失败', err));
    },

    // ========== 投标 ==========
    handleBid() {
      if (this.isBidding || this.remainingTime <= 0 || !this.isConnected) return;
      this.isBidding = true;
      fetch(this.bidSubmitUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ bidId: '123' }),
      })
        .then(r => r.json())
        .then(data => {
          if (data.code === 200) {
            alert('投标成功！');
            this.remainingTime = 0;
          } else {
            alert(data.msg || '投标失败');
          }
        })
        .catch(() => alert('网络异常'))
        .finally(() => { this.isBidding = false; });
    },

    // ========== 公告关闭 ==========
    onAnnouncementClosed(data) {
      console.log('公告关闭', data);
      // 可在此跳转或关闭弹窗
 
      console.log('[App] 投标已截止，开始清理资源', data);

      // // ---------- 1. 关掉所有定时器 ----------
      // // 这是“每5分钟校准”的定时器
      // if (this.timeSyncTimer) {
      //   clearInterval(this.timeSyncTimer);
      //   this.timeSyncTimer = null;
      // }
      // // 这是“心跳检测”的定时器
      // if (this.heartbeatTimer) {
      //   clearInterval(this.heartbeatTimer);
      //   this.heartbeatTimer = null;
      // }

      // // ---------- 2. 断开连接 ----------
      // // 如果你当前使用的是 SharedWorker
      // if (this.usingWorker && this.sharedWorker) {
      //   // 告诉 Worker 停止（需要配合第2步修改 worker 文件）
      //   this.sharedWorker.port.postMessage({ type: 'stop' });
      //   // 关闭当前 Tab 的通信端口
      //   this.sharedWorker.port.close();
      //   this.sharedWorker = null;
      //   this.usingWorker = false;
      // }

      // // 如果你当前使用的是降级普通 SSE
      // if (this.eventSource) {
      //   this.eventSource.close();
      //   this.eventSource = null;
      //   this.usingFallback = false;
      // }

      // // 更新连接状态为断开
      // this.isConnected = false;

      // // ---------- 3. 执行你的业务逻辑（比如弹窗或跳转） ----------
      // // 例如：this.$router.push('/result');
      // // 或者弹个提示框
      // alert('投标已截止！');
 
    },
     handleLoginSuccess() {
      this.isLoggedIn = true;
    },
    handleSelectMenu(key) {
      switch (key) {
        case '1':
          this.currentPage = 'home';
          break;
        case '2':
          this.currentPage = 'pet';
          break;
        case '3':
          this.currentPage = 'user';
          break;
        case '4':
          this.currentPage = 'application';
          break;
        case '5':
          this.currentPage = 'adoption';
          break;
        case '6':
           this.currentPage = 'biddingPanel';
        default:
          break;
      }
    }
  },
};
</script>

<style>
/* 你的全局样式 */
.main-content { position: relative; }
</style>