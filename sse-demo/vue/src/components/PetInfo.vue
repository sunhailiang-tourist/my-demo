<template>
  <div class="bid-container">
    <!-- 1. 连接状态展示 -->
    <div class="status-bar">
      <span class="status-dot" :class="connectionClass"></span>
      <span class="status-text">{{ connectionText }}</span>
      <span v-if="!isConnected && reconnectCount > 0" class="retry-info">
        正在尝试重连 ({{ reconnectCount }}/5)
      </span>
    </div>

    <!-- 2. 倒计时展示 -->
    <div class="countdown-area">
      <h2>投标倒计时1</h2>
      <div class="time-display" :class="{ 'time-warning': remainingTime <= 60 }">
        {{ formattedTime }}
      </div>
    </div>

    <!-- 3. 投标按钮 -->
    <button 
      class="bid-btn" 
      :disabled="!isBidAvailable"
      @click="handleBid"
    >
      {{ isBidding ? '提交中...' : '立即投标' }}
    </button>

    <!-- 额外状态提示 -->
    <p v-if="announcementMsg" class="announcement-tip">{{ announcementMsg }}</p>
  </div>
</template>

<script>
export default {
  name: 'BiddingPanel',
  data() {
    return {
      // 核心数据
      remainingTime: 0,        // 剩余秒数
      isConnected: false,      // SSE 连接是否正常
      isBidding: false,        // 是否正在投标（防重复点击）
      announcementMsg: '',     // 公告状态变化提示

      // SSE 实例
      eventSource: null,
      
      // 重连机制
      reconnectCount: 0,
      maxReconnect: 5,
      reconnectTimer: null,

      // 接口地址（请替换成你的实际地址）
      sseUrl: 'http://localhost:3000/api/bidding-stream/123',
      syncTimeUrl: 'http://localhost:3000/api/bidding/123/server-time',
      bidSubmitUrl: 'http://localhost:3000/api/bidding/123/submit',
      
      // 截止时间戳（用于校准）
      serverDeadline: null,
    };
  },

  computed: {
    // 连接状态样式
    connectionClass() {
      return this.isConnected ? 'online' : 'offline';
    },
    connectionText() {
      return this.isConnected ? '已连接服务器' : '连接断开，正在重连...';
    },
    // 格式化倒计时（HH:MM:SS）
    formattedTime() {
      if (this.remainingTime < 0) return '00:00:00';
      const h = String(Math.floor(this.remainingTime / 3600)).padStart(2, '0');
      const m = String(Math.floor((this.remainingTime % 3600) / 60)).padStart(2, '0');
      const s = String(this.remainingTime % 60).padStart(2, '0');
      return `${h}:${m}:${s}`;
    },
    // 按钮是否可用（连接正常 + 倒计时未结束 + 未在提交中）
    isBidAvailable() {
      return this.isConnected && this.remainingTime > 0 && !this.isBidding;
    },
  },

  mounted() {
    // 1. 监听页面可见性变化（解决浏览器切后台/休眠导致的时钟不准）
    document.addEventListener('visibilitychange', this.handleVisibilityChange);
    
    // 2. 建立 SSE 连接
    this.connectSSE();

    // 3. 首次加载主动同步一次服务器绝对时间
    this.syncServerTime();
  },

  beforeDestroy() {
    // 清理所有资源
    document.removeEventListener('visibilitychange', this.handleVisibilityChange);
    this.closeSSE();
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  },

  methods: {
    // ---------- SSE 连接核心 ----------
    connectSSE() {
      this.closeSSE(); // 确保旧连接已关闭

      // 加时间戳防止浏览器缓存
      const url = `${this.sseUrl}?_t=${Date.now()}`;
      this.eventSource = new EventSource(url);

      // 连接成功回调
      this.eventSource.onopen = () => {
        this.isConnected = true;
        this.reconnectCount = 0; // 重连成功，重置计数
        console.log('[SSE] 连接已建立');
      };

      // 接收服务器推送消息（对应你的场景 2、4）
      this.eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          // 假设后端数据结构：{ type: 'time', value: 120 } 或 { type: 'announcement', status: 'closed', msg: '申购已截止' }
          if (data.type === 'time') {
            // 仅当页面可见时更新UI，隐藏时忽略，等恢复时走接口校准
            if (document.visibilityState === 'visible') {
              this.remainingTime = data.value;
            }
          } else if (data.type === 'announcement') {
            // 公告状态变化（关闭弹窗或提示）
            this.announcementMsg = data.msg || '公告状态已更新';
            if (data.status === 'closed') {
              // 业务逻辑：例如强制跳转或关闭申购弹窗
              this.$emit('announcement-closed', data);
            }
          }
        } catch (e) {
          console.warn('[SSE] 解析消息失败', e);
        }
      };

      // 连接错误/断开（配合指数退避重连）
      this.eventSource.onerror = (error) => {
        console.error('[SSE] 连接异常', error);
        this.isConnected = false;
        this.eventSource?.close();

        // 指数退避重连
        if (this.reconnectCount < this.maxReconnect) {
          const delay = Math.min(1000 * Math.pow(2, this.reconnectCount), 30000);
          this.reconnectCount++;
          if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
          this.reconnectTimer = setTimeout(() => {
            console.log(`[SSE] 第 ${this.reconnectCount} 次重连...`);
            this.connectSSE();
          }, delay);
        } else {
          console.error('[SSE] 达到最大重连次数，请手动刷新页面');
          this.$message?.error('服务器连接中断，请刷新页面重试');
        }
      };
    },

    // 关闭 SSE
    closeSSE() {
      if (this.eventSource) {
        this.eventSource.close();
        this.eventSource = null;
      }
      this.isConnected = false;
    },

    // ---------- 场景1：页面可见性变化时校准时间 ----------
    handleVisibilityChange() {
      if (document.visibilityState === 'visible') {
        console.log('[页面可见] 同步服务器最新时间');
        this.syncServerTime();
        // 如果连接已断开，立即尝试重连
        if (!this.isConnected && this.reconnectCount < this.maxReconnect) {
          this.connectSSE();
        }
      }
    },

    // 调用接口获取服务器绝对截止时间，覆盖本地倒计时
    syncServerTime() {
      // 加上时间戳防止CDN/浏览器缓存
      fetch(`${this.syncTimeUrl}?_=${Date.now()}`)
        .then((res) => {
          if (!res.ok) throw new Error('网络错误');
          return res.json();
        })
        .then((data) => {
          // 假设后端返回 { deadline: 1719999999999 } (毫秒时间戳)
          if (data.deadline) {
            const current = Date.now();
            this.remainingTime = Math.max(0, Math.floor((data.deadline - current) / 1000));
            this.serverDeadline = data.deadline;
          }
        })
        .catch((err) => {
          console.warn('[同步时间] 失败，使用SSE推送值', err);
        });
    },

    // ---------- 投标按钮逻辑 ----------
    handleBid() {
      if (!this.isBidAvailable) return;

      this.isBidding = true;
      // 调用投标接口
      fetch(this.bidSubmitUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ bidId: '123' }), // 具体参数
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.code === 200) {
            this.$message?.success('投标成功！');
            // 成功后可以关闭页面或禁用按钮
            this.remainingTime = 0; 
          } else {
            this.$message?.error(data.msg || '投标失败');
          }
        })
        .catch((err) => {
          this.$message?.error('网络异常，请重试');
          console.error('[投标] 异常', err);
        })
        .finally(() => {
          this.isBidding = false;
        });
    },
  },
};
</script>

<style scoped>
.bid-container {
  max-width: 500px;
  margin: 50px auto;
  padding: 30px;
  background: #ffffff;
  border-radius: 16px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  text-align: center;
}

/* 状态栏 */
.status-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-bottom: 24px;
  font-size: 14px;
  color: #666;
}
.status-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  transition: background-color 0.3s;
}
.status-dot.online {
  background-color: #34c759;
  box-shadow: 0 0 8px rgba(52, 199, 89, 0.4);
}
.status-dot.offline {
  background-color: #ff3b30;
  box-shadow: 0 0 8px rgba(255, 59, 48, 0.4);
  animation: blink 1s infinite;
}
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
.retry-info {
  color: #ff9500;
  font-size: 12px;
  margin-left: 6px;
}

/* 倒计时 */
.countdown-area {
  margin: 20px 0 30px;
}
.countdown-area h2 {
  font-weight: 400;
  color: #333;
  font-size: 18px;
  margin-bottom: 8px;
}
.time-display {
  font-size: 56px;
  font-weight: 700;
  letter-spacing: 4px;
  color: #1c1c1e;
  font-variant-numeric: tabular-nums;
  transition: color 0.3s;
}
.time-warning {
  color: #ff3b30;
  animation: pulse 1s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}

/* 投标按钮 */
.bid-btn {
  width: 100%;
  padding: 16px 0;
  font-size: 18px;
  font-weight: 600;
  color: white;
  background: #007aff;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: 0 4px 12px rgba(0, 122, 255, 0.3);
}
.bid-btn:hover:not(:disabled) {
  background: #0066d9;
  transform: translateY(-1px);
}
.bid-btn:disabled {
  background: #a9a9b0;
  box-shadow: none;
  cursor: not-allowed;
  opacity: 0.7;
}

/* 公告提示 */
.announcement-tip {
  margin-top: 16px;
  padding: 10px;
  background: #fff6e5;
  color: #c73b00;
  border-radius: 8px;
  font-size: 14px;
  border-left: 4px solid #ff9500;
}
</style>