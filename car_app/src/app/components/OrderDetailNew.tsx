import { AppInfo, PaymentMethod } from '../App';
import { StatusBar } from './StatusBar';

type OrderDetailNewProps = {
  app: AppInfo;
  paymentMethod: PaymentMethod;
  onBack: () => void;
};

export function OrderDetailNew({ app, paymentMethod, onBack }: OrderDetailNewProps) {
  // Mock order data based on current time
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
    <div className="h-screen flex flex-col bg-[#11131a] overflow-hidden">
      {/* Background radial glow */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[#262c38]/40 via-[#11131a]/80 to-[#0b0c10] pointer-events-none" />
      
      <StatusBar />

      {/* Header */}
      <div className="w-full flex items-center px-8 pt-2 pb-6 relative z-10">
        <button 
          onClick={onBack}
          className="text-[#888d9a] hover:text-white transition-colors p-2 -ml-2 rounded-full hover:bg-white/5"
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="m15 18-6-6 6-6"/>
          </svg>
        </button>
        <div className="flex-1 flex justify-center">
          <h1 className="text-[#e2e4e9] text-xl font-medium tracking-wide">JDO BYOD 订单详情</h1>
        </div>
        <div className="w-10"></div> {/* Spacer for centering */}
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-y-auto px-8 relative z-10">
        <div className="w-full max-w-[600px] mx-auto min-h-full flex flex-col justify-center py-8">
          <div className="w-full rounded-[24px] bg-[#1a1c25] border border-[#3b4050] shadow-2xl shadow-black/40 overflow-hidden">
            {/* Hardware Image Header */}
          <div className="w-full h-[220px] relative">
            <img 
              src={app.requiredDevice.image} 
              alt={app.requiredDevice.name}
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#1a1c25] to-transparent"></div>
            <div className="absolute bottom-6 left-8 right-8">
              <div className="inline-flex items-center gap-2 bg-[#00d4aa]/20 text-[#00d4aa] px-3 py-1 rounded-full text-sm font-medium mb-3 border border-[#00d4aa]/30">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                  <polyline points="22 4 12 14.01 9 11.01"/>
                </svg>
                交易成功
              </div>
              <h2 className="text-2xl font-medium text-white shadow-sm">{app.requiredDevice.name}</h2>
            </div>
          </div>

          {/* Details Section */}
          <div className="p-8 space-y-6">
            <div className="space-y-4">
              <h3 className="text-[#8e95a5] text-sm font-medium uppercase tracking-wider mb-2">订单信息</h3>
              
              <div className="flex justify-between items-center pb-4 border-b border-[#2a2e39]">
                <span className="text-[#8e95a5]">订单编号</span>
                <span className="text-[#d1d5db] font-mono text-sm">{orderNumber}</span>
              </div>
              
              <div className="flex justify-between items-center pb-4 border-b border-[#2a2e39]">
                <span className="text-[#8e95a5]">交易时间</span>
                <span className="text-[#d1d5db] text-sm">{dateStr} {timeStr}</span>
              </div>
              
              <div className="flex justify-between items-center pb-4 border-b border-[#2a2e39]">
                <span className="text-[#8e95a5]">支付方式</span>
                <span className="text-[#d1d5db] text-sm flex items-center gap-2">
                  {paymentMethod === 'wechat' ? (
                    <>
                      <svg className="w-4 h-4 text-[#2bc253]" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M8.2 13.8c-2.9 0-5.3-2-5.3-4.5 0-2.5 2.4-4.5 5.3-4.5 2.9 0 5.3 2 5.3 4.5 0 2.5-2.4 4.5-5.3 4.5zm8.9 4.3c-2.4 0-4.4-1.6-4.4-3.7 0-2.1 2-3.7 4.4-3.7 2.4 0 4.4 1.6 4.4 3.7 0 2.1-2 3.7-4.4 3.7z"/>
                      </svg>
                      微信支付
                    </>
                  ) : (
                    <>
                      <span className="text-[#1677ff] font-bold text-sm leading-none">支</span>
                      支付宝
                    </>
                  )}
                </span>
              </div>

              <div className="flex justify-between items-center pb-4 border-b border-[#2a2e39]">
                <span className="text-[#8e95a5]">激活应用</span>
                <span className="text-[#e2e4e9] font-medium flex items-center gap-2">
                  <span className="w-5 h-5 bg-[#292d38] rounded flex items-center justify-center text-xs border border-[#3b4050]">
                    {app.icon}
                  </span>
                  {app.name}
                </span>
              </div>
            </div>

            <div className="pt-4 flex justify-between items-end">
              <span className="text-[#8e95a5] text-base">实付款</span>
              <div className="text-3xl font-medium bg-gradient-to-r from-[#e2e4e9] to-[#9ca3af] bg-clip-text text-transparent">
                ¥{app.requiredDevice.price.toFixed(2)}
              </div>
            </div>
          </div>
          
          <div className="p-8 pt-0 mt-4">
            <button
              onClick={onBack}
              className="w-full bg-gradient-to-b from-[#3a3f4e] to-[#252834] text-[#e2e4e9] py-4 rounded-[16px] font-medium text-lg shadow-lg border-t border-[#4a5060] hover:brightness-110 active:scale-95 transition-all"
            >
              返回首页
            </button>
          </div>
        </div>
        </div>
      </div>
    </div>
  );
}
