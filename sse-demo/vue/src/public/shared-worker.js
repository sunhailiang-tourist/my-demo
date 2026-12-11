// =========================================================
// 文件：public/shared-worker.js
// 作用：所有 Tab 共享一个 SSE 连接，并广播消息
// =========================================================

let ports = [];                 // 所有连接的 Tab 端口
let sseConnection = null;       // 唯一 SSE 连接
let isConnecting = false;       // 防止重复创建
let reconnectTimer = null;
let retryCount = 0;
const MAX_RETRY = 10;

// 缓存最新数据（新 Tab 连接时立即同步）
let latestData = {
  time: 0,
  announcement: { status: 'open', msg: '' }
};

// 心跳自检（Worker 内部）
let lastMessageTime = Date.now();

// 广播消息给所有 Tab
function broadcast(data) {
  ports = ports.filter(port => {
    try {
      port.postMessage(data);
      return true;
    } catch (e) {
      return false;
    }
  });
}

// 关闭 SSE
function closeSSE() {
  if (sseConnection) {
    sseConnection.close();
    sseConnection = null;
  }
  isConnecting = false;
  if (reconnectTimer) {
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
  }
}

// 建立 SSE 连接（单例）
function connectSSE() {
  if (sseConnection || isConnecting) return;
  isConnecting = true;

  // 使用完整后端地址（根据你的实际环境修改）
  const sseUrl = 'http://localhost:3000/api/bidding-stream/123';
  console.log('[Worker] 建立 SSE 连接...');
  try {
    sseConnection = new EventSource(sseUrl);

    sseConnection.onopen = () => {
      console.log('[Worker] SSE 连接成功');
      isConnecting = false;
      retryCount = 0;
      lastMessageTime = Date.now();
    };

    sseConnection.onmessage = (event) => {
      lastMessageTime = Date.now();
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'time') {
          latestData.time = data.value;
        } else if (data.type === 'announcement') {
          latestData.announcement = data;
        }
        broadcast(data);
      } catch (e) {
        console.warn('[Worker] 解析消息失败', e);
      }
    };

    sseConnection.onerror = (error) => {
      console.error('[Worker] SSE 异常', error);
      closeSSE();
      // 指数退避重连
      if (retryCount < MAX_RETRY) {
        const delay = Math.min(1000 * Math.pow(2, retryCount), 60000);
        retryCount++;
        reconnectTimer = setTimeout(() => {
          connectSSE();
        }, delay);
      } else {
        broadcast({ type: 'error', msg: '服务器连接中断，请刷新页面' });
      }
    };
  } catch (err) {
    console.error('[Worker] 创建 EventSource 失败', err);
    isConnecting = false;
  }
}

// Worker 内部心跳检测（每 10 秒检查）
setInterval(() => {
  const gap = Date.now() - lastMessageTime;
  if (gap > 30000 && sseConnection) {
    console.warn('[Worker] 内部心跳超时，重建 SSE');
    closeSSE();
    connectSSE();
  }
}, 10000);

// ---------- SharedWorker 生命周期 ----------
self.onconnect = (event) => {
  const port = event.ports[0];
  ports.push(port);
  console.log(`[Worker] Tab 连接，当前 ${ports.length} 个`);

  // 接收来自 Tab 的消息
  port.onmessage = (msgEvent) => {
    const { type } = msgEvent.data || {};

          // ========== 新增：处理停止指令 ==========
      // if (type === 'stop') {
      //   // 把这个 Tab 从列表中移除
      //   ports = ports.filter(p => p !== port);
      //   // 关闭 Worker 内部的 SSE 连接（断了后端推送）
      //   closeSSE();
      //   console.log('[Worker] 已停止，SSE 连接已关闭');
      //   return; // 结束，不再执行下面的代码
      // }

    if (type === 'register') {
      // 如果没有连接，则建立
      if (!sseConnection && !isConnecting) {
        connectSSE();
      }
      // 立即发送缓存数据给该 Tab
      port.postMessage({
        type: 'sync',
        data: latestData
      });
    }

    if (type === 'unregister') {
      ports = ports.filter(p => p !== port);
      console.log(`[Worker] Tab 注销，剩余 ${ports.length} 个`);
      if (ports.length === 0) {
        closeSSE();
      }
    }
  };

  // 被动断开清理
  port.onclose = () => {
    ports = ports.filter(p => p !== port);
    if (ports.length === 0) {
      closeSSE();
    }
  };
};