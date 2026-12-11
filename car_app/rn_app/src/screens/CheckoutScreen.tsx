import type { ReactNode } from 'react';
import { useEffect, useMemo, useState } from 'react';
import {
  Image,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  useWindowDimensions,
  View,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import QRCode from 'react-native-qrcode-svg';
import Svg, { Path } from 'react-native-svg';

import type { AppInfo, Order, PaymentMethod } from '../domain/types';
import { computeCoverCropInsetsDesign } from '../layout/designScale';
import { useStageScale } from '../layout/StageScaleContext';
import { colors } from '../tokens/colors';
import { radius } from '../tokens/radius';
import { deviceImageSource } from '../utils/deviceImageSource';

type Props = {
  app: AppInfo;
  order: Order | null;
  selectedPaymentMethod: PaymentMethod;
  onBack: () => void;
  onSelectPaymentMethod: (method: PaymentMethod) => void;
  onPlaceOrder: () => void;
  onPaymentComplete: () => void;
};

const MAX_CHECKOUT_WIDTH = 1200;
const ACCENT = colors.accent;

/** 各应用配套设备规格文案 */
const DEVICE_EDITION: Record<string, string> = {
  aroma: '经典车载款',
  game: 'Switch 专用版',
  ktv: '双麦豪华版',
};

/**
 * 核心结账区（双栏主体）：先 ×0.85，再 ×0.95，再整体 ×0.9（在中间内容上再缩小 10%）。
 * 用 z() 统一进尺寸，避免对 ScrollView 子树做 transform 导致内容高度与视觉不一致。
 */
const CORE_SHRINK_BASE = 0.85 * 0.95 * 0.9;

/** 支付二维码弹窗整体缩小 20%（×0.8） */
const MODAL_SHRINK = 0.8;

function makeModalStyles(stageScale: number) {
  const m = (n: number) => Math.round(n * MODAL_SHRINK * stageScale * 100) / 100;
  const qrSize = m(208);
  const closeHitSlop = {
    top: Math.round(m(12)),
    bottom: Math.round(m(12)),
    left: Math.round(m(12)),
    right: Math.round(m(12)),
  };
  const styles = StyleSheet.create({
    modalOverlay: {
      flex: 1,
      backgroundColor: 'rgba(0,0,0,0.8)',
      alignItems: 'center',
      justifyContent: 'center',
      padding: m(24),
    },
    modalCard: {
      width: m(420),
      borderRadius: m(radius.xxl),
      backgroundColor: colors.surface2,
      borderWidth: 1,
      borderColor: colors.border,
      padding: m(24),
    },
    modalClose: {
      position: 'absolute',
      right: m(10),
      top: m(10),
      zIndex: 20,
      elevation: 20,
      minWidth: m(44),
      minHeight: m(44),
      padding: m(8),
      alignItems: 'center',
      justifyContent: 'center',
    },
    modalCloseIcon: {
      color: colors.textMuted,
      fontSize: m(20),
      fontWeight: '600',
    },
    modalTitle: {
      textAlign: 'center',
      color: '#ffffff',
      fontSize: m(22),
      fontWeight: '800',
      marginTop: m(8),
    },
    modalSubTitle: {
      textAlign: 'center',
      color: '#7a8398',
      fontSize: m(14),
      marginTop: m(8),
      marginBottom: m(18),
    },
    qrPlaceholder: {
      alignSelf: 'center',
      width: m(220),
      height: m(220),
      borderRadius: m(radius.xl),
      backgroundColor: '#ffffff',
      alignItems: 'center',
      justifyContent: 'center',
      overflow: 'hidden',
    },
    timerText: {
      marginTop: m(18),
      textAlign: 'center',
      color: colors.accent,
      fontSize: m(20),
      fontWeight: '900',
      letterSpacing: m(2),
    },
    orderText: {
      marginTop: m(12),
      textAlign: 'center',
      color: '#7a8398',
      fontFamily: 'monospace',
      fontSize: m(12),
    },
    simulateBtn: {
      marginTop: m(18),
      height: m(52),
      borderRadius: m(radius.lg),
      borderWidth: 1,
      borderColor: 'rgba(0,212,170,0.3)',
      backgroundColor: 'rgba(0,212,170,0.08)',
      alignItems: 'center',
      justifyContent: 'center',
    },
    simulateText: {
      color: colors.accent,
      fontSize: m(15),
      fontWeight: '900',
      letterSpacing: m(2),
    },
    qrLoadingText: {
      color: '#11131a',
      fontSize: m(14),
    },
  });
  return { styles, qrSize, closeHitSlop };
}

function makeStyles(z: (n: number) => number) {
  return StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.surface0,
  },
  topBar: {
    paddingTop: z(28),
    paddingBottom: z(20),
  },
  backRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(16),
    alignSelf: 'flex-start',
    minHeight: z(44),
  },
  backCircle: {
    width: z(44),
    height: z(44),
    borderRadius: z(22),
    backgroundColor: '#151923',
    borderWidth: 1,
    borderColor: '#232938',
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkoutLabel: {
    color: '#8b93a5',
    fontWeight: '800',
    letterSpacing: z(3.2),
    fontSize: z(15),
  },
  scroll: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
    width: '100%',
    paddingBottom: z(72),
  },
  coreWrap: {
    width: '100%',
    maxWidth: z(MAX_CHECKOUT_WIDTH),
    alignSelf: 'center',
  },
  row: {
    flexDirection: 'row',
    gap: z(40),
    alignItems: 'flex-start',
    width: '100%',
  },
  leftCol: {
    flex: 1,
    gap: z(40),
    minWidth: 0,
  },
  rightCol: {
    width: z(420),
    flexShrink: 0,
  },
  productCard: {
    backgroundColor: colors.surface2,
    borderRadius: z(24),
    borderWidth: 1,
    borderColor: colors.border,
    padding: z(24),
    flexDirection: 'row',
    gap: z(24),
    shadowColor: '#000',
    shadowOffset: { width: 0, height: z(12) },
    shadowOpacity: 0.25,
    shadowRadius: z(20),
    elevation: z(8),
  },
  productImageWrap: {
    width: z(200),
    height: z(200),
    borderRadius: z(radius.lg),
    overflow: 'hidden',
    backgroundColor: '#1e2330',
  },
  productImage: {
    width: '100%',
    height: '100%',
  },
  productBody: {
    flex: 1,
    justifyContent: 'center',
    paddingVertical: z(8),
  },
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: z(12),
    paddingVertical: z(4),
    borderRadius: 999,
    borderWidth: 1,
    borderColor: '#3b4358',
    color: '#828ba0',
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(1.6),
    marginBottom: z(16),
  },
  productTitle: {
    color: '#e2e6f0',
    fontSize: z(22),
    fontWeight: '800',
    marginBottom: z(16),
    letterSpacing: z(0.5),
    lineHeight: z(28),
  },
  productDesc: {
    color: '#7a8398',
    fontSize: z(13),
    lineHeight: z(20),
    marginBottom: z(24),
  },
  variantRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(12),
  },
  variantDots: {
    flexDirection: 'row',
  },
  dotDark: {
    width: z(24),
    height: z(24),
    borderRadius: z(12),
    backgroundColor: '#111827',
    borderWidth: 2,
    borderColor: '#151822',
    marginRight: z(-8),
  },
  dotAccent: {
    width: z(24),
    height: z(24),
    borderRadius: z(12),
    backgroundColor: ACCENT,
    borderWidth: 2,
    borderColor: '#151822',
  },
  variantText: {
    color: '#7a8398',
    fontSize: z(12),
  },
  shippingSection: {
    gap: z(16),
  },
  shippingHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: z(8),
  },
  sectionTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(12),
  },
  sectionHeading: {
    color: '#e2e6f0',
    fontSize: z(13),
    fontWeight: '800',
    letterSpacing: z(1.6),
  },
  changeBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(4),
  },
  changeText: {
    color: ACCENT,
    fontSize: z(11),
    fontWeight: '800',
    letterSpacing: z(1.6),
  },
  addressCard: {
    backgroundColor: colors.surface2,
    borderRadius: z(20),
    borderWidth: 1,
    borderColor: colors.border,
    padding: z(24),
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  addressLeft: {
    flex: 1,
    paddingRight: z(16),
  },
  addressName: {
    color: '#e2e6f0',
    fontSize: z(15),
    fontWeight: '600',
    marginBottom: z(8),
  },
  addressLine: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: z(8),
  },
  pinIcon: {
    marginTop: z(2),
  },
  addressText: {
    flex: 1,
    color: '#7a8398',
    fontSize: z(13),
    lineHeight: z(20),
  },
  validatedCol: {
    alignItems: 'center',
    gap: z(8),
  },
  validatedCircle: {
    width: z(32),
    height: z(32),
    borderRadius: z(16),
    backgroundColor: 'rgba(0,212,170,0.1)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  validatedText: {
    color: ACCENT,
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(2),
  },
  paymentSection: {
    gap: z(16),
  },
  paymentGrid: {
    flexDirection: 'row',
    gap: z(16),
  },
  payOption: {
    flex: 1,
    padding: z(20),
    borderRadius: z(20),
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface2,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    minWidth: 0,
  },
  payOptionSelected: {
    borderColor: ACCENT,
    backgroundColor: '#1a222f',
    shadowColor: ACCENT,
    shadowOffset: { width: 0, height: 0 },
    shadowOpacity: 0.15,
    shadowRadius: z(16),
    elevation: z(4),
  },
  payOptionLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(16),
    flex: 1,
    minWidth: 0,
  },
  wechatIconBox: {
    width: z(40),
    height: z(40),
    borderRadius: z(12),
    backgroundColor: 'rgba(43,194,83,0.1)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  wechatGlyph: {
    color: '#2bc253',
    fontSize: z(16),
    fontWeight: '800',
  },
  alipayIconBox: {
    width: z(40),
    height: z(40),
    borderRadius: z(12),
    backgroundColor: 'rgba(22,119,255,0.1)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  alipayGlyph: {
    color: '#1677ff',
    fontSize: z(18),
    fontWeight: '800',
  },
  payTag: {
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(2),
    marginBottom: z(4),
  },
  payTagAccent: {
    color: ACCENT,
  },
  payTagMuted: {
    color: '#7a8398',
  },
  payTitle: {
    color: '#e2e6f0',
    fontSize: z(15),
    fontWeight: '600',
  },
  payCheck: {
    width: z(20),
    height: z(20),
    borderRadius: z(10),
    backgroundColor: ACCENT,
    alignItems: 'center',
    justifyContent: 'center',
  },
  summaryCard: {
    backgroundColor: colors.surface2,
    borderRadius: z(32),
    borderWidth: 1,
    borderColor: colors.border,
    padding: z(32),
    shadowColor: '#000',
    shadowOffset: { width: 0, height: z(16) },
    shadowOpacity: 0.35,
    shadowRadius: z(24),
    elevation: z(12),
  },
  summaryTitle: {
    color: '#e2e6f0',
    fontSize: z(18),
    fontWeight: '800',
    letterSpacing: z(0.5),
    marginBottom: z(32),
  },
  summaryRows: {
    gap: z(16),
    marginBottom: z(32),
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  muted: {
    color: '#7a8398',
    fontSize: z(15),
  },
  value: {
    color: '#e2e6f0',
    fontSize: z(15),
  },
  freeText: {
    color: ACCENT,
    fontWeight: '800',
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginBottom: z(24),
  },
  totalLabel: {
    color: '#7a8398',
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(2),
    marginBottom: z(8),
  },
  totalRow: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    justifyContent: 'space-between',
    marginBottom: z(32),
  },
  totalValue: {
    color: ACCENT,
    fontSize: z(36),
    fontWeight: '900',
  },
  inclTax: {
    color: '#7a8398',
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(1.2),
    marginBottom: z(4),
  },
  promoWrap: {
    marginBottom: z(24),
    position: 'relative',
  },
  promoInput: {
    backgroundColor: colors.surface0,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: z(radius.lg),
    paddingVertical: z(16),
    paddingLeft: z(20),
    paddingRight: z(100),
    color: '#ffffff',
    fontSize: z(13),
    fontWeight: '800',
    letterSpacing: z(1.2),
  },
  applyBtn: {
    position: 'absolute',
    right: z(8),
    top: z(8),
    bottom: z(8),
    paddingHorizontal: z(16),
    borderRadius: z(12),
    backgroundColor: '#232836',
    alignItems: 'center',
    justifyContent: 'center',
  },
  applyText: {
    color: '#e2e6f0',
    fontSize: z(11),
    fontWeight: '800',
    letterSpacing: z(1.2),
  },
  placeOrderPress: {
    borderRadius: z(20),
    overflow: 'hidden',
    marginBottom: z(24),
  },
  placeOrderBtn: {
    height: z(56),
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: '#4b5563',
  },
  placeOrderText: {
    color: '#ffffff',
    fontSize: z(15),
    fontWeight: '800',
    letterSpacing: z(2.4),
  },
  trustBlock: {
    alignItems: 'center',
    gap: z(24),
  },
  encryptRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(8),
  },
  encryptText: {
    color: '#7a8398',
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(1.6),
  },
  trustIconsRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    gap: z(32),
    borderTopWidth: 1,
    borderTopColor: colors.border,
    paddingTop: z(24),
    width: '100%',
  },
  trustItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(8),
  },
  trustIconCircle: {
    width: z(32),
    height: z(32),
    borderRadius: z(16),
    backgroundColor: '#11141c',
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  trustItemText: {
    color: '#7a8398',
    fontSize: z(10),
    fontWeight: '800',
    letterSpacing: z(0.8),
    lineHeight: z(14),
  },
  });
}

export function CheckoutScreen({
  app,
  order,
  selectedPaymentMethod,
  onBack,
  onSelectPaymentMethod,
  onPlaceOrder,
  onPaymentComplete,
}: Props) {
  const { width: winW, height: winH } = useWindowDimensions();
  const { scale: stageScale } = useStageScale();
  const relax = stageScale > 1 ? Math.min(1, (stageScale - 1) / 0.333) : 0;
  // Checkout is already tuned smaller for baseline; relax back toward 1 on scaled-up stages.
  const coreShrinkEffective = CORE_SHRINK_BASE + (1 - CORE_SHRINK_BASE) * relax;
  /** Extra legibility on large automotive panels (e.g. 2560×1600). */
  const visualScale = coreShrinkEffective * (1 + relax * 0.1);
  const z = useMemo(
    () => (n: number) => Math.round(n * visualScale * 100) / 100,
    [visualScale],
  );
  const styles = useMemo(() => makeStyles(z), [z]);
  const coverCrop = useMemo(
    () => computeCoverCropInsetsDesign(winW, winH, stageScale),
    [winW, winH, stageScale],
  );
  const edgePad = useMemo(
    () => ({
      paddingLeft: z(40) + coverCrop.left + z(12),
      paddingRight: z(40) + coverCrop.right + z(12),
    }),
    [z, coverCrop.left, coverCrop.right],
  );
  const scrollEdge = useMemo(
    () => ({
      paddingHorizontal: z(40) + coverCrop.left + z(8),
      paddingTop: z(16) + coverCrop.top + z(12),
    }),
    [z, coverCrop.left, coverCrop.top],
  );
  const modal = useMemo(() => makeModalStyles(stageScale), [stageScale]);
  const [showQRModal, setShowQRModal] = useState(false);
  const [timeLeft, setTimeLeft] = useState(180);
  const [promoCode, setPromoCode] = useState('');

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

  const priceStr = app.requiredDevice.price.toLocaleString('en-US', {
    minimumFractionDigits: 2,
  });

  const paymentUri = useMemo(() => {
    if (!order) return '';
    return selectedPaymentMethod === 'wechat'
      ? `wxp://pay/${order.orderNumber}`
      : `alipay://pay/${order.orderNumber}`;
  }, [order, selectedPaymentMethod]);

  const PayOption = (props: {
    tag: string;
    tagAccent: boolean;
    title: string;
    selected: boolean;
    onPress: () => void;
    leftSlot: ReactNode;
  }) => {
    return (
      <Pressable
        onPress={props.onPress}
        style={[styles.payOption, props.selected ? styles.payOptionSelected : null]}
      >
        <View style={styles.payOptionLeft}>
          {props.leftSlot}
          <View>
            <Text
              style={[
                styles.payTag,
                props.tagAccent ? styles.payTagAccent : styles.payTagMuted,
              ]}
            >
              {props.tag}
            </Text>
            <Text style={styles.payTitle}>{props.title}</Text>
          </View>
        </View>
        {props.selected ? (
          <View style={styles.payCheck}>
            <Svg width={z(12)} height={z(12)} viewBox="0 0 24 24" fill="none">
              <Path
                d="M5 13l4 4L19 7"
                stroke="#0b0d14"
                strokeWidth={z(3)}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </Svg>
          </View>
        ) : null}
      </Pressable>
    );
  };

  const backIcon = z(20);

  return (
    <View style={styles.root}>
      <View style={[styles.topBar, edgePad]}>
        <Pressable
          onPress={onBack}
          style={styles.backRow}
          accessibilityRole="button"
          accessibilityLabel="返回"
        >
          <View style={styles.backCircle}>
            <Svg width={backIcon} height={backIcon} viewBox="0 0 24 24" fill="none">
              <Path
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
                stroke="#c5cad6"
                strokeWidth={2.5}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </Svg>
          </View>
          <Text style={styles.checkoutLabel}>返回</Text>
        </Pressable>
      </View>

      <ScrollView
        style={styles.scroll}
        contentContainerStyle={[styles.scrollContent, scrollEdge]}
      >
        <View style={styles.coreWrap}>
          <View style={styles.row}>
          <View style={styles.leftCol}>
            <View style={styles.productCard}>
              <View style={styles.productImageWrap}>
                <Image
                  source={deviceImageSource(app.requiredDevice.image)}
                  style={styles.productImage}
                  resizeMode="cover"
                />
              </View>
              <View style={styles.productBody}>
                <Text style={styles.badge}>JDO BYOD</Text>
                <Text style={styles.productTitle}>{app.requiredDevice.name}</Text>
                <Text style={styles.productDesc}>{app.description}</Text>
                <View style={styles.variantRow}>
                  <View style={styles.variantDots}>
                    <View style={styles.dotDark} />
                    <View style={styles.dotAccent} />
                  </View>
                  <Text style={styles.variantText}>
                    {DEVICE_EDITION[app.id] ?? '标准版'}
                  </Text>
                </View>
              </View>
            </View>

            <View style={styles.shippingSection}>
              <View style={styles.shippingHeader}>
                <View style={styles.sectionTitleRow}>
                  <Svg width={z(16)} height={z(16)} viewBox="0 0 24 24" fill="none">
                    <Path
                      d="M8 14v3m4-3v3m4-3v3M3 21h18M3 10h18M3 7l9-4 9 4M4 10h16v11H4V10z"
                      stroke={ACCENT}
                      strokeWidth={z(2)}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </Svg>
                  <Text style={styles.sectionHeading}>配送信息</Text>
                </View>
                <Pressable hitSlop={z(8)}>
                  <View style={styles.changeBtn}>
                    <Text style={styles.changeText}>修改</Text>
                    <Svg width={z(12)} height={z(12)} viewBox="0 0 24 24" fill="none">
                      <Path
                        d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z"
                        stroke={ACCENT}
                        strokeWidth={z(2)}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </Svg>
                  </View>
                </Pressable>
              </View>
              <View style={styles.addressCard}>
                <View style={styles.addressLeft}>
                  <Text style={styles.addressName}>张先生</Text>
                  <View style={styles.addressLine}>
                    <Svg width={z(16)} height={z(16)} viewBox="0 0 24 24" fill="none" style={styles.pinIcon}>
                      <Path
                        d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                        stroke="#7a8398"
                        strokeWidth={z(2)}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                      <Path
                        d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                        stroke="#7a8398"
                        strokeWidth={z(2)}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </Svg>
                    <Text style={styles.addressText}>
                      上海市浦东新区张江高科技园区{'\n'}碧波路 888 号 JDO 车载体验中心
                    </Text>
                  </View>
                </View>
                <View style={styles.validatedCol}>
                  <View style={styles.validatedCircle}>
                    <Svg width={z(16)} height={z(16)} viewBox="0 0 24 24" fill="none">
                      <Path
                        d="M5 13l4 4L19 7"
                        stroke={ACCENT}
                        strokeWidth={z(2)}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </Svg>
                  </View>
                  <Text style={styles.validatedText}>已验证</Text>
                </View>
              </View>
            </View>

            <View style={styles.paymentSection}>
              <View style={styles.sectionTitleRow}>
                <Svg width={z(16)} height={z(16)} viewBox="0 0 24 24" fill="none">
                  <Path
                    d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
                    stroke={ACCENT}
                    strokeWidth={z(2)}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </Svg>
                <Text style={styles.sectionHeading}>安全支付</Text>
              </View>
              <View style={styles.paymentGrid}>
                <PayOption
                  tag="WeChat Pay"
                  tagAccent
                  title="微信支付"
                  selected={selectedPaymentMethod === 'wechat'}
                  onPress={() => onSelectPaymentMethod('wechat')}
                  leftSlot={
                    <View style={styles.wechatIconBox}>
                      <Text style={styles.wechatGlyph}>微</Text>
                    </View>
                  }
                />
                <PayOption
                  tag="Alipay"
                  tagAccent={false}
                  title="支付宝"
                  selected={selectedPaymentMethod === 'alipay'}
                  onPress={() => onSelectPaymentMethod('alipay')}
                  leftSlot={
                    <View style={styles.alipayIconBox}>
                      <Text style={styles.alipayGlyph}>支</Text>
                    </View>
                  }
                />
              </View>
            </View>
          </View>

          <View style={styles.rightCol}>
            <View style={styles.summaryCard}>
              <Text style={styles.summaryTitle}>订单摘要</Text>

              <View style={styles.summaryRows}>
                <View style={styles.summaryRow}>
                  <Text style={styles.muted}>商品金额</Text>
                  <Text style={styles.value}>¥{priceStr}</Text>
                </View>
                <View style={styles.summaryRow}>
                  <Text style={styles.muted}>配送服务</Text>
                  <Text style={[styles.value, styles.freeText]}>免运费</Text>
                </View>
                <View style={styles.summaryRow}>
                  <Text style={styles.muted}>安装服务</Text>
                  <Text style={styles.value}>¥0.00</Text>
                </View>
              </View>

              <View style={styles.divider} />

              <Text style={styles.totalLabel}>应付总额</Text>
              <View style={styles.totalRow}>
                <Text style={styles.totalValue}>¥{priceStr}</Text>
                <Text style={styles.inclTax}>含税</Text>
              </View>

              <View style={styles.promoWrap}>
                <TextInput
                  value={promoCode}
                  onChangeText={setPromoCode}
                  placeholder="优惠码"
                  placeholderTextColor="#4b5563"
                  style={styles.promoInput}
                  autoCapitalize="characters"
                />
                <Pressable style={styles.applyBtn} hitSlop={z(4)}>
                  <Text style={styles.applyText}>应用</Text>
                </Pressable>
              </View>

              <Pressable
                onPress={() => {
                  onPlaceOrder();
                  setShowQRModal(true);
                }}
                style={styles.placeOrderPress}
              >
                <LinearGradient
                  colors={['#3b4358', '#232836']}
                  start={{ x: 0.5, y: 0 }}
                  end={{ x: 0.5, y: 1 }}
                  style={styles.placeOrderBtn}
                >
                  <Text style={styles.placeOrderText}>提交订单</Text>
                </LinearGradient>
              </Pressable>

              <View style={styles.trustBlock}>
                <View style={styles.encryptRow}>
                  <Svg width={z(12)} height={z(12)} viewBox="0 0 24 24" fill="none">
                    <Path
                      d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
                      stroke="#7a8398"
                      strokeWidth={z(2)}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </Svg>
                  <Text style={styles.encryptText}>256 位加密 · 安全交易保障</Text>
                </View>
                <View style={styles.trustIconsRow}>
                  <View style={styles.trustItem}>
                    <View style={styles.trustIconCircle}>
                      <Svg width={z(16)} height={z(16)} viewBox="0 0 24 24" fill="none">
                        <Path
                          d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                          stroke="#7a8398"
                          strokeWidth={z(2)}
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </Svg>
                    </View>
                    <Text style={styles.trustItemText}>
                      30 天{'\n'}无忧退换
                    </Text>
                  </View>
                  <View style={styles.trustItem}>
                    <View style={styles.trustIconCircle}>
                      <Svg width={z(16)} height={z(16)} viewBox="0 0 24 24" fill="none">
                        <Path
                          d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                          stroke="#7a8398"
                          strokeWidth={z(2)}
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </Svg>
                    </View>
                    <Text style={styles.trustItemText}>
                      2 年{'\n'}质保服务
                    </Text>
                  </View>
                </View>
              </View>
            </View>
          </View>
        </View>
        </View>
      </ScrollView>

      <Modal transparent visible={showQRModal} animationType="fade" onRequestClose={() => setShowQRModal(false)}>
        <View style={modal.styles.modalOverlay}>
          <View style={modal.styles.modalCard}>
            <Text style={modal.styles.modalTitle}>
              {selectedPaymentMethod === 'wechat' ? '微信支付' : '支付宝支付'}
            </Text>
            <Text style={modal.styles.modalSubTitle}>
              请使用{selectedPaymentMethod === 'wechat' ? '微信' : '支付宝'}扫码完成支付
            </Text>

            <View style={modal.styles.qrPlaceholder}>
              {order && paymentUri ? (
                <QRCode
                  value={paymentUri}
                  size={modal.qrSize}
                  color="#0b0d14"
                  backgroundColor="#ffffff"
                />
              ) : (
                <Text style={modal.styles.qrLoadingText}>生成订单中…</Text>
              )}
            </View>

            <Text style={modal.styles.timerText}>{formattedTime}</Text>
            {order ? <Text style={modal.styles.orderText}>订单号: {order.orderNumber}</Text> : null}
            <Pressable onPress={onPaymentComplete} style={modal.styles.simulateBtn}>
              <Text style={modal.styles.simulateText}>模拟扫码成功</Text>
            </Pressable>

            <Pressable
              accessibilityRole="button"
              accessibilityLabel="关闭"
              hitSlop={modal.closeHitSlop}
              onPress={() => setShowQRModal(false)}
              style={modal.styles.modalClose}
            >
              <Text style={modal.styles.modalCloseIcon}>✕</Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </View>
  );
}
