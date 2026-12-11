import { useEffect, useState } from 'react';

type PaymentSuccessNewProps = {
  amount: number;
  onBackToHome: () => void;
  onViewOrder: () => void;
};

export function PaymentSuccessNew({ amount, onBackToHome, onViewOrder }: PaymentSuccessNewProps) {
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
    <div className="h-screen flex flex-col bg-[#1e2936]">
      {/* 顶部标题 */}
      <div className="px-8 py-6">
        <div className="text-white/60 text-sm">
          <span>PAYMENT STATUS</span>
        </div>
      </div>

      {/* 主内容区 */}
      <div className="flex-1 flex items-center justify-center px-8">
        <div className="max-w-md w-full">
          {/* 成功图标 */}
          <div
            className={`mb-8 flex justify-center transition-all duration-700 ${
              showSuccess ? 'scale-100 opacity-100' : 'scale-50 opacity-0'
            }`}
          >
            <div className="relative">
              <div className="absolute inset-0 bg-[#00d4aa]/30 rounded-full blur-3xl animate-pulse"></div>
              <div className="relative w-24 h-24 rounded-full bg-[#2a3d4f] border-4 border-[#00d4aa] flex items-center justify-center">
                <svg className="w-12 h-12 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                </svg>
              </div>
            </div>
          </div>

          {/* 成功标题 */}
          <div
            className={`text-center mb-8 transition-all duration-700 delay-200 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <h1 className="text-3xl font-medium text-white mb-6">Payment Successful</h1>
            <div className="text-5xl font-medium bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] bg-clip-text text-transparent mb-8">
              ¥{amount.toFixed(2)}
            </div>
          </div>

          {/* 订单详情 */}
          <div
            className={`bg-[#2a3d4f]/50 rounded-2xl p-6 mb-8 transition-all duration-700 delay-300 border border-[#3a4d5f]/50 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <h3 className="text-xs text-[#9ca3af] mb-4 uppercase">Order Summary</h3>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-[#9ca3af]">Order number</span>
                <span className="text-white/90 font-mono">{orderNumber}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#9ca3af]">Oct 10, 2024 - 18:26</span>
                <span className="text-white/90">{dateStr} {timeStr}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#9ca3af]">Payment method</span>
                <span className="text-white/90">扫码支付</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#9ca3af]">Transaction</span>
                <span className="text-[#00d4aa] flex items-center gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-[#00d4aa]"></span>
                  已完成
                </span>
              </div>
            </div>
          </div>

          {/* 操作按钮 */}
          <div
            className={`space-y-3 transition-all duration-700 delay-500 ${
              showSuccess ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'
            }`}
          >
            <button
              onClick={onViewOrder}
              className="w-full bg-gradient-to-r from-[#00d4aa] to-[#00a0ff] text-white py-4 rounded-xl font-medium text-base hover:shadow-xl hover:shadow-[#00d4aa]/20 transition-all"
            >
              VIEW ORDER DETAIL
            </button>
            <button
              onClick={onBackToHome}
              className="w-full bg-[#2a3d4f]/50 border border-[#3a4d5f]/50 text-white/90 py-4 rounded-xl font-medium text-base hover:bg-[#2a3d4f] transition-all"
            >
              BACK TO DASHBOARD
            </button>
          </div>
        </div>
      </div>

      {/* 底部导航点 */}
      <div className="pb-8">
        <div className="flex justify-center gap-2">
          <div className="w-2 h-2 rounded-full bg-[#00d4aa]"></div>
          <div className="w-2 h-2 rounded-full bg-[#3a4d5f]"></div>
          <div className="w-2 h-2 rounded-full bg-[#3a4d5f]"></div>
          <div className="w-2 h-2 rounded-full bg-[#3a4d5f]"></div>
        </div>
      </div>
    </div>
  );
}
