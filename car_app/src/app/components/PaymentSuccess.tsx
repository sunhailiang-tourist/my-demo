import { useEffect, useState } from 'react';
import { StatusBar } from './StatusBar';
import { BottomNav } from './BottomNav';

type PaymentSuccessProps = {
  amount: number;
  onBackToHome: () => void;
};

export function PaymentSuccess({ amount, onBackToHome }: PaymentSuccessProps) {
  const [showSuccess, setShowSuccess] = useState(false);

  useEffect(() => {
    setTimeout(() => setShowSuccess(true), 100);
  }, []);

  const orderNumber = `ORD${Date.now().toString().slice(-10)}`;
  const currentDate = new Date();
  const dateStr = currentDate.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  });
  const timeStr = currentDate.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  });

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-[#0a0e1a] via-[#0f1419] to-[#1a1e2e]">
      <StatusBar />

      <div className="flex-1 flex items-center justify-center px-8 pb-24">
        <div className="max-w-lg w-full">
          <div
            className={`mb-8 flex justify-center transition-all duration-700 ${
              showSuccess ? 'scale-100 opacity-100' : 'scale-50 opacity-0'
            }`}
          >
            <div className="relative">
              <div className="absolute inset-0 bg-[#00d4aa]/30 rounded-full blur-3xl animate-pulse"></div>
              <div className="relative w-32 h-32 rounded-full bg-gradient-to-br from-[#00d4aa]/20 to-[#00a0ff]/20 border-4 border-[#00d4aa] flex items-center justify-center">
                <svg className="w-16 h-16 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                </svg>
              </div>
            </div>
          </div>

          <div
            className={`text-center mb-8 transition-all duration-700 delay-200 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <h1 className="text-3xl font-medium text-white/90 mb-4">Payment Successful</h1>
            <div className="text-5xl font-medium bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] bg-clip-text text-transparent">
              ¥{amount.toFixed(2)}
            </div>
          </div>

          <div
            className={`bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 rounded-3xl p-6 mb-6 transition-all duration-700 delay-300 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <h3 className="text-sm text-[#9ca3af] mb-4">ORDER DETAILS</h3>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-[#6b7280]">Order number</span>
                <span className="text-white/90 font-mono">{orderNumber}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#6b7280]">Oct 10, 2024 - 18:26</span>
                <span className="text-white/90">{dateStr} {timeStr}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#6b7280]">Payment method</span>
                <span className="text-white/90">扫码支付</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#6b7280]">Transaction</span>
                <span className="text-[#00d4aa] flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#00d4aa]"></span>
                  已完成
                </span>
              </div>
            </div>
          </div>

          <div
            className={`bg-gradient-to-r from-[#00d4aa]/10 to-[#00a0ff]/10 border border-[#00d4aa]/30 rounded-2xl p-5 mb-8 transition-all duration-700 delay-400 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <div className="flex items-start gap-3">
              <svg className="w-6 h-6 text-[#00d4aa] mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
              </svg>
              <div className="flex-1 text-sm">
                <p className="text-[#00d4aa] font-medium mb-1">设备配送中</p>
                <p className="text-[#e5e7eb]">
                  您购买的设备将在3-5个工作日内配送到车，设备到达后即可使用相关功能
                </p>
              </div>
            </div>
          </div>

          <div
            className={`space-y-3 transition-all duration-700 delay-500 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <button
              onClick={onBackToHome}
              className="w-full bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] text-white py-4 rounded-2xl font-medium text-lg hover:shadow-xl hover:shadow-[#00d4aa]/20 transition-all"
            >
              VIEW ORDER DETAIL
            </button>
            <button
              onClick={onBackToHome}
              className="w-full bg-gradient-to-br from-[#1a2332]/80 to-[#0f1419]/80 backdrop-blur-sm border border-[#2a3441]/50 text-[#e5e7eb] py-4 rounded-2xl font-medium hover:border-[#00d4aa]/30 transition-all"
            >
              BACK TO DASHBOARD
            </button>
          </div>

          <div
            className={`mt-8 text-center text-xs text-[#6b7280] transition-all duration-700 delay-600 ${
              showSuccess ? 'opacity-100' : 'opacity-0'
            }`}
          >
            <p>支付遇到问题? 联系客服: 400-888-8888</p>
          </div>
        </div>
      </div>

      <BottomNav />
    </div>
  );
}
