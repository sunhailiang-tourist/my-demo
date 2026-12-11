<template>
  <div id="app">
    <Login v-if="!isLoggedIn" @login-success="handleLoginSuccess" />
    <div v-else class="main-content">
      <Navigation @select-menu="handleSelectMenu" />

      <!-- 页面内容（根据 currentPage 切换） -->
      <Home v-if="currentPage === 'home'" />
      <!-- <PetInfo v-else-if="currentPage === 'pet'" /> -->
      <UserManagement v-else-if="currentPage === 'user'" />
      <AdoptionApplication v-else-if="currentPage === 'application'" />
      <AdoptionStatus v-else-if="currentPage === 'adoption'" />

      <!-- ============================================ -->
      <!-- BiddingPanel 固定显示，不依赖 currentPage     -->
      <!-- 不传任何 props，自己从 $root 读取数据         -->
      <!-- ============================================ -->
      <!-- <BiddingPanel /> -->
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

      // 普通 SSE（强制使用，避免 SharedWorker 干扰）
      eventSource: null,

      // 心跳超时检测
      lastMessageTime: Date.now(),
      heartbeatTimer: null,

      timeSyncTimer: null, // 5分钟校准定时器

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

        // 调用统一的清理方法
        this.onAnnouncementClosed({ status: 'closed', msg: '投标已截止' });
      }
    },
  },

  mounted() {
     window.__app = this;
    document.addEventListener('visibilitychange', this.handleVisibilityChange);

    // ======== 强制使用普通 SSE（最稳定） ========
    this.connectFallbackSSE();

    // 5分钟校准定时器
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
        this.eventSource?.close();
        this.connectFallbackSSE();
      }
    }, 10000);
  },

  beforeDestroy() {
    document.removeEventListener('visibilitychange', this.handleVisibilityChange);
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }
    if (this.heartbeatTimer) clearInterval(this.heartbeatTimer);
    if (this.timeSyncTimer) clearInterval(this.timeSyncTimer);
  },

  methods: {
    // ========== 登录和菜单 ==========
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
          break;
        default:
          break;
      }
    },

    // ========== 普通 SSE 连接（强制使用，确保稳定） ==========
    connectFallbackSSE() {
      if (this.eventSource) {
        this.eventSource.close();
        this.eventSource = null;
      }
      console.log('[App] 建立 SSE 连接...');
      const sseUrl = 'http://localhost:3000/api/bidding-stream/123';
      this.eventSource = new EventSource(sseUrl);

      // 使用箭头函数确保 this 指向 Vue 实例
      this.eventSource.onopen = () => {
        this.isConnected = true;
        this.lastMessageTime = Date.now();
        console.log('[App] SSE 连接成功');
      };

      this.eventSource.onmessage = (event) => {
        this.lastMessageTime = Date.now();
        console.log('[App] 收到 SSE 消息:', event.data);
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'time') {
            this.remainingTime = data.value;
            this.isConnected = true;
            console.log('[App] 更新剩余时间:', data.value);
          } else if (data.type === 'announcement') {
            this.announcementMsg = data.msg || '';
            if (data.status === 'closed') {
              this.onAnnouncementClosed(data);
            }
          }
        } catch (e) {
          console.warn('[App] 解析 SSE 消息失败', e);
        }
      };

      this.eventSource.onerror = (error) => {
        console.error('[App] SSE 异常', error);
        this.isConnected = false;
        this.eventSource?.close();
        // 3秒后尝试重连
        setTimeout(() => {
          if (!this.isConnected) {
            this.connectFallbackSSE();
          }
        }, 3000);
      };
    },

    // ========== 页面可见性变化 ==========
    handleVisibilityChange() {
      if (document.visibilityState === 'visible') {
        console.log('[App] 页面可见，校准时间');
        this.syncServerTime();
        if (!this.isConnected) {
          this.connectFallbackSSE();
        } else {
          this.lastMessageTime = Date.now(); // 刷新心跳
        }
      }
    },

    // ========== 同步服务器时间 ==========
    syncServerTime() {
      console.log('[App] 开始同步服务器时间...');
      fetch(`${this.syncTimeUrl}?_=${Date.now()}`)
        .then((r) => r.json())
        .then((data) => {
          if (data.deadline) {
            const now = Date.now();
            this.remainingTime = Math.max(0, Math.floor((data.deadline - now) / 1000));
            console.log('[App] 时间校准成功，剩余秒数:', this.remainingTime);
          }
        })
        .catch((err) => console.warn('[App] 时间校准失败', err));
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
        .then((r) => r.json())
        .then((data) => {
          if (data.code === 200) {
            alert('投标成功！');
            this.remainingTime = 0;
          } else {
            alert(data.msg || '投标失败');
          }
        })
        .catch(() => alert('网络异常'))
        .finally(() => {
          this.isBidding = false;
        });
    },

    // ========== 公告关闭（统一清理逻辑） ==========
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
      // if (this.eventSource) {
      //   this.eventSource.close();
      //   this.eventSource = null;
      // }

      // // 更新连接状态为断开
      // this.isConnected = false;

      // // ---------- 3. 执行你的业务逻辑（比如弹窗或跳转） ----------
      // // 例如：this.$router.push('/result');
      // alert('投标已截止！');
    },
  },
};
</script>

<style>
/* 你的全局样式 */
.main-content {
  position: relative;
}
</style>