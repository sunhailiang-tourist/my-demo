import { useEffect, useMemo, useState } from 'react';
import {
  Image,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';

import type { AppInfo, Order, PaymentMethod } from '../domain/types';
import { colors } from '../tokens/colors';
import { radius } from '../tokens/radius';

type Props = {
  app: AppInfo;
  order: Order | null;
  selectedPaymentMethod: PaymentMethod;
  onBack: () => void;
  onSelectPaymentMethod: (method: PaymentMethod) => void;
  onPlaceOrder: () => void;
  onPaymentComplete: () => void;
};

export function CheckoutScreen({
  app,
  order,
  selectedPaymentMethod,
  onBack,
  onSelectPaymentMethod,
  onPlaceOrder,
  onPaymentComplete,
}: Props) {
  const [showQRModal, setShowQRModal] = useState(false);
  const [timeLeft, setTimeLeft] = useState(180);

  useEffect(() => {
    if (!showQRModal) return;
    setTimeLeft(180);
    const timer = setInterval(() => {
      setTimeLeft((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [showQRModal]);

  const formattedTime = useMemo(() => {
    const mins = Math.floor(timeLeft / 60);
    const secs = timeLeft % 60;
    return `${mins}:${String(secs).padStart(2, '0')}`;
  }, [timeLeft]);

  return (
    <View style={styles.root}>
      <View style={styles.topBar}>
        <Pressable onPress={onBack} style={styles.backBtn}>
          <Text style={styles.backText}>← CHECKOUT</Text>
        </Pressable>
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.row}>
          <View style={styles.leftCol}>
            <View style={styles.productCard}>
              <View style={styles.productImageWrap}>
                <Image
                  source={{ uri: app.requiredDevice.image }}
                  style={styles.productImage}
                  resizeMode="cover"
                />
              </View>
              <View style={{ flex: 1 }}>
                <Text style={styles.badge}>SMART ECOSYSTEM</Text>
                <Text style={styles.productTitle}>{app.requiredDevice.name}</Text>
                <Text style={styles.productDesc}>{app.requiredDevice.description}</Text>
              </View>
            </View>

            <Text style={styles.sectionTitle}>SECURE PAYMENT</Text>
            <View style={styles.paymentRow}>
              <PayOption
                label="微信支付"
                selected={selectedPaymentMethod === 'wechat'}
                onPress={() => onSelectPaymentMethod('wechat')}
              />
              <PayOption
                label="支付宝"
                selected={selectedPaymentMethod === 'alipay'}
                onPress={() => onSelectPaymentMethod('alipay')}
              />
            </View>
          </View>

          <View style={styles.rightCol}>
            <View style={styles.summaryCard}>
              <Text style={styles.summaryTitle}>ORDER SUMMARY</Text>
              <View style={styles.summaryRow}>
                <Text style={styles.muted}>Subtotal</Text>
                <Text style={styles.value}>
                  ¥{app.requiredDevice.price.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                </Text>
              </View>
              <View style={styles.summaryRow}>
                <Text style={styles.muted}>Shipping (Express)</Text>
                <Text style={[styles.value, { color: colors.accent, fontWeight: '700' }]}>FREE</Text>
              </View>

              <View style={styles.divider} />

              <Text style={styles.totalLabel}>Total Amount</Text>
              <Text style={styles.totalValue}>
                ¥{app.requiredDevice.price.toLocaleString('en-US', { minimumFractionDigits: 2 })}
              </Text>

              <Pressable
                onPress={() => {
                  onPlaceOrder();
                  setShowQRModal(true);
                }}
                style={styles.placeOrderBtn}
              >
                <Text style={styles.placeOrderText}>PLACE ORDER</Text>
              </Pressable>
            </View>
          </View>
        </View>
      </ScrollView>

      <Modal transparent visible={showQRModal} animationType="fade" onRequestClose={() => setShowQRModal(false)}>
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Pressable onPress={() => setShowQRModal(false)} style={styles.modalClose}>
              <Text style={{ color: colors.textMuted, fontSize: 18 }}>✕</Text>
            </Pressable>
            <Text style={styles.modalTitle}>
              {selectedPaymentMethod === 'wechat' ? '微信支付' : '支付宝支付'}
            </Text>
            <Text style={styles.modalSubTitle}>
              请使用{selectedPaymentMethod === 'wechat' ? '微信' : '支付宝'}扫码完成支付
            </Text>

            <View style={styles.qrPlaceholder}>
              {order ? (
                <View style={styles.qrFallback}>
                  <Text style={styles.qrFallbackTitle}>QR READY</Text>
                  <Text style={styles.qrFallbackValue}>
                    {selectedPaymentMethod === 'wechat'
                      ? `wxp://pay/${order.orderNumber}`
                      : `alipay://pay/${order.orderNumber}`}
                  </Text>
                </View>
              ) : (
                <Text style={{ color: '#11131a' }}>生成订单中…</Text>
              )}
            </View>

            <Text style={styles.timerText}>{formattedTime}</Text>
            {order ? (
              <Text style={styles.orderText}>订单号: {order.orderNumber}</Text>
            ) : null}
            <Pressable onPress={onPaymentComplete} style={styles.simulateBtn}>
              <Text style={styles.simulateText}>模拟扫码成功</Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </View>
  );
}

function PayOption(props: { label: string; selected: boolean; onPress: () => void }) {
  return (
    <Pressable
      onPress={props.onPress}
      style={[styles.payOption, props.selected ? styles.payOptionSelected : null]}
    >
      <Text style={{ color: '#e2e6f0', fontSize: 15, fontWeight: '600' }}>{props.label}</Text>
      {props.selected ? <Text style={{ color: colors.accent, fontWeight: '800' }}>✓</Text> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.surface0,
  },
  topBar: {
    paddingHorizontal: 40,
    paddingTop: 28,
    paddingBottom: 12,
  },
  backBtn: {
    alignSelf: 'flex-start',
  },
  backText: {
    color: colors.textMuted,
    fontWeight: '800',
    letterSpacing: 2.5,
    fontSize: 13,
  },
  scrollContent: {
    paddingHorizontal: 40,
    paddingBottom: 40,
  },
  row: {
    flexDirection: 'row',
    gap: 28,
    alignItems: 'flex-start',
  },
  leftCol: {
    flex: 1,
    gap: 24,
  },
  rightCol: {
    width: 420,
  },
  productCard: {
    backgroundColor: colors.surface2,
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 18,
    flexDirection: 'row',
    gap: 18,
  },
  productImageWrap: {
    width: 180,
    height: 180,
    borderRadius: radius.lg,
    overflow: 'hidden',
    backgroundColor: '#1e2330',
  },
  productImage: {
    width: '100%',
    height: '100%',
  },
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: '#3b4358',
    color: '#828ba0',
    fontSize: 10,
    fontWeight: '800',
    letterSpacing: 1.2,
    marginBottom: 10,
  },
  productTitle: {
    color: '#e2e6f0',
    fontSize: 22,
    fontWeight: '800',
    marginBottom: 10,
  },
  productDesc: {
    color: '#7a8398',
    fontSize: 13,
    lineHeight: 18,
  },
  sectionTitle: {
    color: '#e2e6f0',
    fontSize: 13,
    fontWeight: '800',
    letterSpacing: 1.5,
    paddingHorizontal: 6,
  },
  paymentRow: {
    flexDirection: 'row',
    gap: 12,
  },
  payOption: {
    flex: 1,
    padding: 16,
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface2,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  payOptionSelected: {
    borderColor: colors.accent,
    backgroundColor: '#1a222f',
  },
  summaryCard: {
    backgroundColor: colors.surface2,
    borderRadius: radius.xxl,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 24,
  },
  summaryTitle: {
    color: '#e2e6f0',
    fontSize: 18,
    fontWeight: '800',
    marginBottom: 18,
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 10,
  },
  muted: {
    color: '#7a8398',
  },
  value: {
    color: '#e2e6f0',
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginVertical: 16,
  },
  totalLabel: {
    color: '#7a8398',
    fontSize: 10,
    fontWeight: '800',
    letterSpacing: 1.6,
    textTransform: 'uppercase',
    marginBottom: 6,
  },
  totalValue: {
    color: colors.accent,
    fontSize: 34,
    fontWeight: '900',
    marginBottom: 18,
  },
  placeOrderBtn: {
    height: 56,
    borderRadius: radius.xl,
    backgroundColor: '#232836',
    borderWidth: 1,
    borderColor: '#4b5563',
    alignItems: 'center',
    justifyContent: 'center',
  },
  placeOrderText: {
    color: '#ffffff',
    fontSize: 15,
    fontWeight: '900',
    letterSpacing: 3,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.8)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  modalCard: {
    width: 420,
    borderRadius: radius.xxl,
    backgroundColor: colors.surface2,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 24,
  },
  modalClose: {
    position: 'absolute',
    right: 18,
    top: 18,
    padding: 6,
  },
  modalTitle: {
    textAlign: 'center',
    color: '#ffffff',
    fontSize: 22,
    fontWeight: '800',
    marginTop: 8,
  },
  modalSubTitle: {
    textAlign: 'center',
    color: '#7a8398',
    marginTop: 8,
    marginBottom: 18,
  },
  qrPlaceholder: {
    alignSelf: 'center',
    width: 220,
    height: 220,
    borderRadius: radius.xl,
    backgroundColor: '#ffffff',
    alignItems: 'center',
    justifyContent: 'center',
  },
  qrFallback: {
    width: '100%',
    height: '100%',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 12,
    gap: 10,
  },
  qrFallbackTitle: {
    color: '#11131a',
    fontSize: 18,
    fontWeight: '800',
    letterSpacing: 1.2,
  },
  qrFallbackValue: {
    color: '#334155',
    fontSize: 11,
    textAlign: 'center',
    fontFamily: 'monospace',
  },
  timerText: {
    marginTop: 18,
    textAlign: 'center',
    color: colors.accent,
    fontSize: 20,
    fontWeight: '900',
    letterSpacing: 2,
  },
  orderText: {
    marginTop: 12,
    textAlign: 'center',
    color: '#7a8398',
    fontFamily: 'monospace',
    fontSize: 12,
  },
  simulateBtn: {
    marginTop: 18,
    height: 52,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: 'rgba(0,212,170,0.3)',
    backgroundColor: 'rgba(0,212,170,0.08)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  simulateText: {
    color: colors.accent,
    fontWeight: '900',
    letterSpacing: 2,
  },
});

