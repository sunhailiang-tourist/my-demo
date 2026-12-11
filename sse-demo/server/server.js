const express = require('express');
const cors = require('cors');

const app = express();
app.use(cors()); // 允许前端跨域调用
app.use(express.json()); // 解析 JSON 请求体

// ---------- 模拟内存数据 ----------
// 假设当前有一个投标活动，ID 为 123
const BID_ID = '123';
// 模拟一个截止时间（当前时间 + 120秒，即2分钟后截止）
let deadlineTimestamp = Date.now() + 120 * 1000; 

// 模拟公告状态: 'open' 开启, 'closed' 关闭
let announcementStatus = 'open'; 

// 存放当前 SSE 连接的客户端响应对象（用于广播）
let sseClients = [];

// ---------- 辅助函数：向所有 SSE 客户端推送消息 ----------
const broadcastToSSE = (data) => {
  // SSE 数据格式要求：以 "data: " 开头，以 "\n\n" 结尾
  const payload = `data: ${JSON.stringify(data)}\n\n`;
  sseClients.forEach((client) => {
    client.write(payload);
  });
};

// ---------- 定时器：倒计时每秒更新 ----------
setInterval(() => {
  // 1. 计算剩余秒数
  const now = Date.now();
  let remaining = Math.max(0, Math.floor((deadlineTimestamp - now) / 1000));

  // 2. 如果倒计时归零，自动关闭公告状态
  if (remaining === 0 && announcementStatus === 'open') {
    announcementStatus = 'closed';
    // 广播公告关闭事件（对应前端场景4）
    broadcastToSSE({
      type: 'announcement',
      status: 'closed',
      msg: '投标时间已截止，申购页面即将关闭'
    });
  }

  // 3. 广播当前倒计时（对应前端场景2）
  broadcastToSSE({
    type: 'time',
    value: remaining
  });

}, 1000); // 每秒执行一次

// ---------- 接口1: SSE 长连接推送 (GET) ----------
// 对应前端 sseUrl: /api/bidding-stream/123
app.get('/api/bidding-stream/:bidId', (req, res) => {
  const { bidId } = req.params;
  if (bidId !== BID_ID) {
    return res.status(404).json({ error: '投标活动不存在' });
  }

  // 设置 SSE 必要的响应头
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Access-Control-Allow-Origin': '*', // CORS 支持
  });

  // 将当前客户端加入广播列表
  sseClients.push(res);
  console.log(`[SSE] 客户端已连接，当前连接数: ${sseClients.length}`);

  // 当客户端断开连接时，从列表中移除
  req.on('close', () => {
    sseClients = sseClients.filter((client) => client !== res);
    console.log(`[SSE] 客户端断开，剩余连接数: ${sseClients.length}`);
    res.end();
  });

  // 刚连上时，立即推送一次当前状态（让前端秒显示）
  const now = Date.now();
  const initRemaining = Math.max(0, Math.floor((deadlineTimestamp - now) / 1000));
  res.write(`data: ${JSON.stringify({ type: 'time', value: initRemaining })}\n\n`);
  res.write(`data: ${JSON.stringify({ type: 'announcement', status: announcementStatus, msg: '当前公告状态' })}\n\n`);
});

// ---------- 接口2: 同步服务器绝对时间 (GET) ----------
// 对应前端 syncTimeUrl: /api/bidding/123/server-time
app.get('/api/bidding/:bidId/server-time', (req, res) => {
  const { bidId } = req.params;
  if (bidId !== BID_ID) {
    return res.status(404).json({ error: '活动不存在' });
  }

  // 返回服务器当前的截止时间戳（毫秒）
  // 前端拿到这个时间，用自己的 Date.now() 计算差值，保证绝对准确
  res.json({
    code: 200,
    deadline: deadlineTimestamp,
    serverNow: Date.now(), // 顺便把服务器当前时间也传回去，方便前端校对
  });
});

// ---------- 接口3: 投标提交 (POST) ----------
// 对应前端 bidSubmitUrl: /api/bidding/123/submit
app.post('/api/bidding/:bidId/submit', (req, res) => {
  const { bidId } = req.params;
  const { userId, amount } = req.body; // 模拟接收参数

  if (bidId !== BID_ID) {
    return res.status(404).json({ code: 404, msg: '活动不存在' });
  }

  // 检查是否已截止
  const now = Date.now();
  if (now >= deadlineTimestamp) {
    return res.json({ code: 400, msg: '投标已截止，无法提交' });
  }

  // 模拟投标业务逻辑（这里你可以加数据库写入）
  console.log(`[投标] 用户 ${userId || '匿名'} 投标成功，金额: ${amount || '默认'}`);

  // 模拟随机失败（用于测试前端重试）
  // if (Math.random() > 0.7) {
  //   return res.status(500).json({ code: 500, msg: '服务器内部错误' });
  // }

  res.json({
    code: 200,
    msg: '投标成功！',
    data: { bidId, submitTime: new Date().toISOString() }
  });
});

// ---------- 额外管理接口：手动修改截止时间（方便测试） ----------
// 你可以访问 http://localhost:3000/api/reset-time?seconds=60 来重置倒计时
app.get('/api/reset-time', (req, res) => {
  const seconds = parseInt(req.query.seconds) || 60;
  deadlineTimestamp = Date.now() + seconds * 1000;
  announcementStatus = 'open'; // 重置时顺便把公告打开
  res.json({ code: 200, msg: `倒计时已重置为 ${seconds} 秒` });
});

// ---------- 启动服务 ----------
const PORT = 3000;
app.listen(PORT, () => {
  console.log(`🚀 投标 SSE 服务已启动: http://localhost:${PORT}`);
  console.log(`📡 SSE 推送地址: http://localhost:${PORT}/api/bidding-stream/${BID_ID}`);
  console.log(`⏱️  当前截止时间: ${new Date(deadlineTimestamp).toLocaleString()}`);
});