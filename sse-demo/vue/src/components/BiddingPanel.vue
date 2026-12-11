<template>
  <div class="bidding-panel">
    <div class="status-bar">
      <span class="status-dot" :class="isConnected ? 'online' : 'offline'"></span>
      <span>{{ isConnected ? '已连接' : '连接断开' }}</span>
    </div>
    <div class="countdown">
      <h3>投标倒计时</h3>
      <div class="time" :class="{ warning: remainingTime <= 60 }">
        {{ formattedTime }}
      </div>
    </div>
    <button class="bid-btn" :disabled="!isBidAvailable" @click="handleBid">
      {{ isBidding ? '提交中...' : '立即投标' }}
    </button>
    <p v-if="announcementMsg" class="announcement">{{ announcementMsg }}</p>
  </div>
</template>

<script>
export default {
  name: 'BiddingPanel',

  // ============================================================
  // 直接从 window.__app 读取数据（因为 this.$root 指向不对）
  // ============================================================

  computed: {
    remainingTime() {
      // 使用 ?? 确保有默认值
      return window.__app?.remainingTime ?? 0;
    },
    isConnected() {
      return window.__app?.isConnected ?? false;
    },
    isBidding() {
      return window.__app?.isBidding ?? false;
    },
    announcementMsg() {
      return window.__app?.announcementMsg ?? '';
    },

    formattedTime() {
      const t = this.remainingTime;
      if (typeof t !== 'number' || t < 0) return '00:00:00';
      const h = String(Math.floor(t / 3600)).padStart(2, '0');
      const m = String(Math.floor((t % 3600) / 60)).padStart(2, '0');
      const s = String(t % 60).padStart(2, '0');
      return `${h}:${m}:${s}`;
    },

    isBidAvailable() {
      return this.isConnected && this.remainingTime > 0 && !this.isBidding;
    },
  },

  methods: {
    handleBid() {
      if (window.__app?.handleBid) {
        window.__app.handleBid();
      } else {
        console.warn('[BiddingPanel] window.__app 上没有 handleBid 方法');
      }
    },
  },
};
</script>

<style scoped>
.bidding-panel {
  /* position: absolute;
  bottom: 30px;
  right: 30px; */
  width: 280px;
  padding: 20px;
  background: #ffffff;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.15);
  z-index: 999;
  font-family: 'Segoe UI', sans-serif;
}
.status-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #555;
}
.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}
.status-dot.online {
  background: #34c759;
}
.status-dot.offline {
  background: #ff3b30;
  animation: blink 1s infinite;
}
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
.countdown h3 {
  margin: 12px 0 4px;
  font-size: 14px;
  font-weight: 500;
  color: #333;
}
.time {
  font-size: 32px;
  font-weight: 700;
  color: #1c1c1e;
  font-variant-numeric: tabular-nums;
}
.time.warning {
  color: #ff3b30;
}
.bid-btn {
  width: 100%;
  margin-top: 12px;
  padding: 10px;
  border: none;
  border-radius: 10px;
  background: #007aff;
  color: white;
  font-weight: 600;
  font-size: 16px;
  cursor: pointer;
  transition: background 0.2s;
}
.bid-btn:disabled {
  background: #a9a9b0;
  cursor: not-allowed;
}
.bid-btn:hover:not(:disabled) {
  background: #0066d9;
}
.announcement {
  margin-top: 10px;
  font-size: 13px;
  color: #c73b00;
  background: #fff6e5;
  padding: 6px 10px;
  border-radius: 6px;
}
</style>