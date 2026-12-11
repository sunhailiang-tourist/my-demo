import { useState, useEffect } from 'react';
import { AppInfo } from '../App';
import { StatusBar } from './StatusBar';
import { BottomNav } from './BottomNav';
import QRCode from 'react-qr-code';

type CheckoutProps = {
  app: AppInfo;
  onPaymentComplete: () => void;
  onBack: () => void;
};

export function Checkout({ app, onPaymentComplete, onBack }: CheckoutProps) {
  const [timeLeft, setTimeLeft] = useState(180);

  useEffect(() => {
    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const orderNumber = `ORD${Date.now().toString().slice(-10)}`;
  const paymentUrl = `wxp://pay/${orderNumber}`;

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-[#0a0e1a] via-[#0f1419] to-[#1a1e2e]">
      <StatusBar />

      <div className="flex-1 overflow-y-auto pb-24">
        <div className="px-8 py-6">
          <div className="flex items-center justify-between mb-6">
            <button onClick={onBack} className="flex items-center gap-2 text-[#9ca3af] hover:text-[#00d4aa] transition-colors">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
              <span className="text-sm">返回</span>
            </button>
            <h1 className="text-xl font-medium text-white/90">收银台</h1>
            <div className="w-16"></div>
          </div>

          <div className="max-w-3xl mx-auto">
            <div className="bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 rounded-3xl p-6 mb-6">
              <div className="flex gap-4">
                <img
                  src={app.requiredDevice.image}
                  alt={app.requiredDevice.name}
                  className="w-28 h-28 rounded-2xl object-cover"
                />
                <div className="flex-1">
                  <h2 className="text-lg font-medium text-white/90 mb-2">{app.requiredDevice.name}</h2>
                  <p className="text-sm text-[#9ca3af] mb-3 line-clamp-2">
                    {app.requiredDevice.description}
                  </p>
                  <div className="flex items-center gap-2">
                    <div className="px-3 py-1 bg-gradient-to-r from-[#00d4aa]/20 to-[#00a0ff]/20 rounded-lg text-xs text-[#00d4aa] border border-[#00d4aa]/30">
                      开通 {app.name}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 rounded-3xl p-6 mb-6">
              <h3 className="text-sm text-[#9ca3af] mb-5">订单摘要</h3>
              <div className="space-y-4 mb-4">
                <div className="flex justify-between text-sm">
                  <span className="text-[#9ca3af]">设备费用</span>
                  <span className="text-white/90">¥{app.requiredDevice.price.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-[#9ca3af]">运费</span>
                  <span className="text-[#00d4aa]">免费</span>
                </div>
                <div className="h-px bg-[#2a3441]/50 my-4"></div>
                <div className="flex justify-between items-center">
                  <span className="text-[#9ca3af]">总计</span>
                  <span className="text-4xl font-medium bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] bg-clip-text text-transparent">
                    ¥{app.requiredDevice.price.toFixed(2)}
                  </span>
                </div>
              </div>
            </div>

            <div className="bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 rounded-3xl p-8">
              <h3 className="text-center text-xl font-medium text-white/90 mb-6">扫码支付</h3>

              <div className="bg-white p-6 rounded-2xl mb-6 mx-auto w-fit shadow-xl shadow-[#00d4aa]/10">
                <QRCode
                  value={paymentUrl}
                  size={220}
                  level="M"
                  className="block"
                />
              </div>

              <div className="text-center space-y-3 mb-8">
                <p className="text-[#9ca3af] text-sm">
                  请使用微信/支付宝扫描二维码完成支付
                </p>
                <div className="flex items-center justify-center gap-2">
                  <span className="text-sm text-[#6b7280]">剩余时间:</span>
                  <span className="text-lg text-[#00d4aa] font-mono font-medium">
                    {formatTime(timeLeft)}
                  </span>
                </div>
                <p className="text-xs text-[#6b7280]">
                  订单号: {orderNumber}
                </p>
              </div>

              <button
                onClick={onPaymentComplete}
                className="w-full bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] text-white py-4 rounded-2xl font-medium hover:shadow-xl hover:shadow-[#00d4aa]/20 transition-all"
              >
                模拟支付成功 (仅演示)
              </button>
            </div>

            <div className="mt-6 text-center text-xs text-[#6b7280] space-y-1">
              <div className="flex items-center justify-center gap-2">
                <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                </svg>
                <p>支付环境安全</p>
              </div>
              <p>由车载支付系统提供安全保障</p>
            </div>
          </div>
        </div>
      </div>

      <BottomNav />
    </div>
  );
}
