import { useState, useEffect } from 'react';
import { AppInfo } from '../App';
import QRCode from 'react-qr-code';

type CheckoutNewProps = {
  app: AppInfo;
  onPaymentComplete: (method: PaymentMethod) => void;
  onBack: () => void;
};

type PaymentMethod = 'wechat' | 'alipay';

export function CheckoutNew({ app, onPaymentComplete, onBack }: CheckoutNewProps) {
  const [selectedPayment, setSelectedPayment] = useState<PaymentMethod>('wechat');
  const [showQRModal, setShowQRModal] = useState(false);
  const [timeLeft, setTimeLeft] = useState(180);

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (showQRModal) {
      timer = setInterval(() => {
        setTimeLeft((prev) => {
          if (prev <= 1) {
            clearInterval(timer);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [showQRModal]);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const handlePlaceOrder = () => {
    setShowQRModal(true);
    setTimeLeft(180); // reset timer
  };

  const orderNumber = `ORD${Date.now().toString().slice(-10)}`;
  const paymentUrl = selectedPayment === 'wechat' ? `wxp://pay/${orderNumber}` : `alipay://pay/${orderNumber}`;

  return (
    <div className="h-screen flex flex-col bg-[#0b0d14] text-white font-sans overflow-hidden">
      {/* Top Header */}
      <div className="px-10 py-8 flex items-center shrink-0">
        <button onClick={onBack} className="flex items-center gap-4 text-[#8b93a5] hover:text-white transition-colors group">
          <div className="w-8 h-8 rounded-full bg-[#151923] flex items-center justify-center group-hover:bg-[#1f2433] transition-colors border border-[#232938]">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
            </svg>
          </div>
          <span className="text-[13px] font-bold tracking-[0.2em]">CHECKOUT</span>
        </button>
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-y-auto px-10 pb-20">
        <div className="max-w-[1200px] mx-auto flex gap-10">
          
          {/* Left Column */}
          <div className="flex-1 flex flex-col gap-10">
            {/* Product Card */}
            <div className="bg-[#151822] rounded-[24px] p-6 flex gap-8 border border-[#232836] shadow-xl">
              <div className="w-[200px] h-[200px] shrink-0 rounded-2xl overflow-hidden bg-[#1e2330]">
                <img
                  src={app.requiredDevice.image}
                  alt={app.requiredDevice.name}
                  className="w-full h-full object-cover"
                />
              </div>
              <div className="flex flex-col justify-center py-2">
                <div className="inline-block px-3 py-1 rounded-full border border-[#3b4358] text-[10px] font-bold tracking-wider text-[#828ba0] w-fit mb-4">
                  SMART ECOSYSTEM
                </div>
                <h2 className="text-2xl font-bold text-[#e2e6f0] leading-tight mb-4 uppercase tracking-wide">
                  {app.requiredDevice.name}
                </h2>
                <p className="text-[13px] text-[#7a8398] leading-relaxed mb-6">
                  {app.requiredDevice.description}
                </p>
                <div className="flex items-center gap-3">
                  <div className="flex -space-x-2">
                    <div className="w-6 h-6 rounded-full bg-[#111827] border-2 border-[#151822]"></div>
                    <div className="w-6 h-6 rounded-full bg-[#00d4aa] border-2 border-[#151822]"></div>
                  </div>
                  <span className="text-[12px] text-[#7a8398]">Midnight Obsidian Edition</span>
                </div>
              </div>
            </div>

            {/* Shipping Destination */}
            <div>
              <div className="flex items-center justify-between mb-4 px-2">
                <div className="flex items-center gap-3">
                  <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 14v3m4-3v3m4-3v3M3 21h18M3 10h18M3 7l9-4 9 4M4 10h16v11H4V10z" />
                  </svg>
                  <h3 className="text-[13px] font-bold tracking-[0.1em] text-[#e2e6f0]">SHIPPING DESTINATION</h3>
                </div>
                <button className="text-[11px] font-bold text-[#00d4aa] tracking-wider hover:text-white transition-colors flex items-center gap-1">
                  CHANGE
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                  </svg>
                </button>
              </div>
              <div className="bg-[#151822] rounded-[20px] p-6 flex justify-between items-center border border-[#232836]">
                <div>
                  <div className="text-[15px] font-medium text-[#e2e6f0] mb-2">Alex Sterling</div>
                  <div className="text-[13px] text-[#7a8398] flex items-start gap-2">
                    <svg className="w-4 h-4 mt-0.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                    </svg>
                    <span>2482 Horizon Parkway, Suite 402<br/>Neo Tokyo, Kanto 150-0002</span>
                  </div>
                </div>
                <div className="flex flex-col items-center gap-2">
                  <div className="w-8 h-8 rounded-full bg-[#00d4aa]/10 flex items-center justify-center">
                    <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                  <span className="text-[10px] font-bold text-[#00d4aa] tracking-widest uppercase">VALIDATED</span>
                </div>
              </div>
            </div>

            {/* Secure Payment */}
            <div>
              <div className="flex items-center gap-3 mb-4 px-2">
                <svg className="w-4 h-4 text-[#00d4aa]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                </svg>
                <h3 className="text-[13px] font-bold tracking-[0.1em] text-[#e2e6f0]">SECURE PAYMENT</h3>
              </div>
              <div className="grid grid-cols-2 gap-4">
                {/* WeChat Pay */}
                <button
                  onClick={() => setSelectedPayment('wechat')}
                  className={`p-5 rounded-[20px] border flex items-center justify-between transition-all ${
                    selectedPayment === 'wechat'
                      ? 'bg-[#1a222f] border-[#00d4aa] shadow-[0_0_20px_rgba(0,212,170,0.1)]'
                      : 'bg-[#151822] border-[#232836] hover:border-[#3b4358]'
                  }`}
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-[#2bc253]/10 flex items-center justify-center shrink-0">
                      <svg className="w-6 h-6 text-[#2bc253]" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M8.2 13.8c-2.9 0-5.3-2-5.3-4.5 0-2.5 2.4-4.5 5.3-4.5 2.9 0 5.3 2 5.3 4.5 0 2.5-2.4 4.5-5.3 4.5zm8.9 4.3c-2.4 0-4.4-1.6-4.4-3.7 0-2.1 2-3.7 4.4-3.7 2.4 0 4.4 1.6 4.4 3.7 0 2.1-2 3.7-4.4 3.7z"/>
                      </svg>
                    </div>
                    <div className="text-left">
                      <div className="text-[10px] font-bold text-[#00d4aa] tracking-widest mb-1 uppercase">Primary</div>
                      <div className="text-[15px] font-medium text-[#e2e6f0]">微信支付</div>
                    </div>
                  </div>
                  {selectedPayment === 'wechat' && (
                    <div className="w-5 h-5 rounded-full bg-[#00d4aa] flex items-center justify-center">
                      <svg className="w-3 h-3 text-black" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                  )}
                </button>

                {/* Alipay */}
                <button
                  onClick={() => setSelectedPayment('alipay')}
                  className={`p-5 rounded-[20px] border flex items-center justify-between transition-all ${
                    selectedPayment === 'alipay'
                      ? 'bg-[#1a222f] border-[#00d4aa] shadow-[0_0_20px_rgba(0,212,170,0.1)]'
                      : 'bg-[#151822] border-[#232836] hover:border-[#3b4358]'
                  }`}
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-[#1677ff]/10 flex items-center justify-center shrink-0">
                      <span className="text-[#1677ff] font-bold text-lg">支</span>
                    </div>
                    <div className="text-left">
                      <div className="text-[10px] font-bold text-[#7a8398] tracking-widest mb-1 uppercase">Digital</div>
                      <div className="text-[15px] font-medium text-[#e2e6f0]">支付宝</div>
                    </div>
                  </div>
                  {selectedPayment === 'alipay' && (
                    <div className="w-5 h-5 rounded-full bg-[#00d4aa] flex items-center justify-center">
                      <svg className="w-3 h-3 text-black" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                  )}
                </button>
              </div>
            </div>
          </div>

          {/* Right Column: Order Summary */}
          <div className="w-[420px] shrink-0">
            <div className="bg-[#151822] rounded-[32px] p-8 border border-[#232836] shadow-2xl sticky top-8">
              <h3 className="text-lg font-bold text-[#e2e6f0] mb-8 tracking-wide">ORDER SUMMARY</h3>

              <div className="space-y-4 mb-8">
                <div className="flex justify-between text-[14px]">
                  <span className="text-[#7a8398]">Subtotal</span>
                  <span className="text-[#e2e6f0]">¥{app.requiredDevice.price.toLocaleString('en-US', { minimumFractionDigits: 2 })}</span>
                </div>
                <div className="flex justify-between text-[14px]">
                  <span className="text-[#7a8398]">Shipping (Express)</span>
                  <span className="text-[#00d4aa] font-bold">FREE</span>
                </div>
                <div className="flex justify-between text-[14px]">
                  <span className="text-[#7a8398]">Import Duties</span>
                  <span className="text-[#e2e6f0]">¥0.00</span>
                </div>
              </div>

              <div className="border-t border-[#232836] pt-6 mb-8">
                <div className="text-[10px] font-bold text-[#7a8398] tracking-widest mb-2 uppercase">Total Amount</div>
                <div className="flex items-end justify-between">
                  <div className="text-4xl font-bold text-[#00d4aa] drop-shadow-[0_0_15px_rgba(0,212,170,0.5)]">
                    ¥{app.requiredDevice.price.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </div>
                  <div className="text-[10px] text-[#7a8398] mb-1 font-bold tracking-wider">INCL. TAX</div>
                </div>
              </div>

              <div className="mb-8 relative">
                <input 
                  type="text" 
                  placeholder="PROMO CODE" 
                  className="w-full bg-[#0b0d14] border border-[#232836] rounded-2xl py-4 pl-5 pr-24 text-[13px] font-bold tracking-wider text-white placeholder-[#4b5563] focus:outline-none focus:border-[#3b4358] transition-colors uppercase"
                />
                <button className="absolute right-2 top-2 bottom-2 bg-[#232836] text-[#e2e6f0] text-[11px] font-bold tracking-wider px-4 rounded-xl hover:bg-[#3b4358] transition-colors">
                  APPLY
                </button>
              </div>

              <button
                onClick={handlePlaceOrder}
                className="w-full bg-gradient-to-b from-[#3b4358] to-[#232836] hover:from-[#4b5563] hover:to-[#2c3344] border border-[#4b5563] text-white py-5 rounded-[20px] text-[15px] font-bold tracking-[0.15em] transition-all shadow-lg active:scale-[0.98] mb-6 uppercase"
              >
                PLACE ORDER
              </button>

              <div className="text-center mb-6">
                <div className="flex items-center justify-center gap-2 text-[10px] font-bold text-[#7a8398] tracking-widest mb-4">
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                  </svg>
                  256-BIT ENCRYPTED SECURE TRANSACTION
                </div>
                
                <div className="flex justify-center gap-8 border-t border-[#232836] pt-6">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-full bg-[#11141c] flex items-center justify-center border border-[#232836]">
                      <svg className="w-4 h-4 text-[#7a8398]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                      </svg>
                    </div>
                    <div className="text-[10px] font-bold text-[#7a8398] tracking-wider leading-tight text-left">
                      30-DAY<br/>RETURNS
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-full bg-[#11141c] flex items-center justify-center border border-[#232836]">
                      <svg className="w-4 h-4 text-[#7a8398]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                      </svg>
                    </div>
                    <div className="text-[10px] font-bold text-[#7a8398] tracking-wider leading-tight text-left">
                      2-YEAR<br/>WARRANTY
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* QR Code Modal Overlay */}
      {showQRModal && (
        <div className="absolute inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center animate-in fade-in duration-200">
          <div className="bg-[#151822] rounded-[32px] p-10 max-w-md w-full border border-[#232836] shadow-2xl relative">
            <button 
              onClick={() => setShowQRModal(false)}
              className="absolute top-6 right-6 text-[#7a8398] hover:text-white transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>

            <div className="text-center mb-8">
              <h2 className="text-2xl font-bold text-white mb-2">
                {selectedPayment === 'wechat' ? '微信支付' : '支付宝支付'}
              </h2>
              <p className="text-[14px] text-[#7a8398]">请使用{selectedPayment === 'wechat' ? '微信' : '支付宝'}扫码完成支付</p>
            </div>

            <div className="bg-white p-6 rounded-[24px] mb-8 mx-auto w-fit">
              <QRCode
                value={paymentUrl}
                size={220}
                level="M"
                className="block"
              />
            </div>

            <div className="text-center space-y-4">
              <div className="flex items-center justify-center gap-3 text-[20px] font-bold text-[#00d4aa] tracking-widest font-mono">
                {formatTime(timeLeft)}
              </div>
              <p className="text-[12px] text-[#7a8398] font-mono">订单号: {orderNumber}</p>
            </div>

            <button
              onClick={() => onPaymentComplete(selectedPayment)}
              className="mt-8 w-full bg-[#00d4aa]/10 hover:bg-[#00d4aa]/20 border border-[#00d4aa]/30 text-[#00d4aa] py-4 rounded-2xl text-[14px] font-bold tracking-widest transition-all"
            >
              模拟扫码成功
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
