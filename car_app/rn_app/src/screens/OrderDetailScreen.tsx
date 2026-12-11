import { useMemo } from 'react';
import {
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from 'react-native';

import type { AppInfo, Order } from '../domain/types';
import { computeCoverCropInsetsDesign, computeDesignScale } from '../layout/designScale';
import { colors } from '../tokens/colors';
import { radius } from '../tokens/radius';
import { deviceImageSource } from '../utils/deviceImageSource';

/** 整体缩小 25%（×0.75），核心卡片再放大 30%。 */
const OUTER_SCALE = 0.75;
const ORDER_CONTENT_BOOST = 1.3;

/** 卡片最大宽度基准（与 web `max-w-[600px]` 同量级，再经 z 缩放） */
const CARD_BASE_WIDTH = 560;

type Props = {
  order: Order;
  app: AppInfo;
  onBack: () => void;
};

export function OrderDetailScreen({ order, app, onBack }: Props) {
  const { width: winW, height: winH } = useWindowDimensions();
  const stageScale = computeDesignScale(winW, winH);
  const relax = stageScale > 1 ? Math.min(1, (stageScale - 1) / 0.333) : 0;
  const scaleEffective =
    (OUTER_SCALE + (1 - OUTER_SCALE) * relax) * ORDER_CONTENT_BOOST;
  const z = (n: number) => Math.round(n * scaleEffective * 100) / 100;
  const styles = useMemo(() => makeStyles(z), [z]);
  const coverCrop = useMemo(
    () => computeCoverCropInsetsDesign(winW, winH, stageScale),
    [winW, winH, stageScale],
  );
  const headerPad = useMemo(
    () => ({
      paddingLeft: z(24) + coverCrop.left + z(12),
      paddingRight: z(24) + coverCrop.right + z(12),
      paddingTop: z(52) + coverCrop.top + z(16),
      paddingBottom: z(24),
    }),
    [z, coverCrop.left, coverCrop.right, coverCrop.top],
  );
  const date = new Date(order.createdAtMs);
  const dateStr = date.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' });
  const timeStr = date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });

  return (
    <View style={styles.root}>
      <View style={[styles.header, headerPad]}>
        <Text style={styles.title}>JDO BYOD 订单详情</Text>
      </View>

      <ScrollView
        style={styles.scroll}
        contentContainerStyle={[
          styles.scrollContent,
          { paddingHorizontal: z(24) + coverCrop.left + z(8) },
        ]}
      >
        <View style={styles.card}>
          <View style={styles.hero}>
            <Image
              source={deviceImageSource(app.requiredDevice.image)}
              style={styles.heroImage}
              resizeMode="cover"
            />
            <View style={styles.heroOverlay} />
            <View style={styles.heroText}>
              <View style={styles.successPill}>
                <Text style={styles.successPillCheck}>✓</Text>
                <Text style={styles.successPillText}>交易成功</Text>
              </View>
              <Text style={styles.heroTitle}>{app.requiredDevice.name}</Text>
            </View>
          </View>

          <View style={styles.body}>
            <Text style={styles.section}>订单信息</Text>
            <Row styles={styles} label="订单编号" value={order.orderNumber} mono />
            <Row styles={styles} label="交易时间" value={`${dateStr} ${timeStr}`} />
            <Row styles={styles} label="支付方式" value={order.paymentMethod === 'wechat' ? '微信支付' : '支付宝'} />
            <Row styles={styles} label="激活应用" value={`${app.icon} ${app.name}`} />

            <View style={styles.bottomRow}>
              <Text style={styles.payLabel}>实付款</Text>
              <Text style={styles.payValue}>¥{order.amount.toFixed(2)}</Text>
            </View>
          </View>

          <View style={styles.footer}>
            <Pressable onPress={onBack} style={styles.primaryBtn}>
              <Text style={styles.primaryText}>返回首页</Text>
            </Pressable>
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

function Row(props: { styles: ReturnType<typeof makeStyles>; label: string; value: string; mono?: boolean }) {
  return (
    <View style={props.styles.row}>
      <Text style={props.styles.rowLabel}>{props.label}</Text>
      <Text style={[props.styles.rowValue, props.mono && props.styles.mono]}>{props.value}</Text>
    </View>
  );
}

function makeStyles(z: (n: number) => number) {
  return StyleSheet.create({
  root: {
    flex: 1,
    width: '100%',
    height: '100%',
    backgroundColor: colors.surface1,
  },
  header: {
    alignItems: 'center',
  },
  title: {
    width: '100%',
    textAlign: 'center',
    color: '#e2e4e9',
    fontSize: z(20),
    fontWeight: '600',
    letterSpacing: z(0.8),
  },
  scroll: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: z(32),
  },
  card: {
    alignSelf: 'center',
    width: z(CARD_BASE_WIDTH),
    borderRadius: z(radius.xl),
    backgroundColor: '#1a1c25',
    borderWidth: 1,
    borderColor: '#3b4050',
    overflow: 'hidden',
  },
  hero: {
    height: z(220),
  },
  heroImage: {
    width: '100%',
    height: '100%',
  },
  heroOverlay: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(0,0,0,0.25)',
  },
  heroText: {
    position: 'absolute',
    left: z(32),
    right: z(32),
    bottom: z(24),
  },
  successPill: {
    alignSelf: 'flex-start',
    flexDirection: 'row',
    alignItems: 'center',
    gap: z(8),
    paddingHorizontal: z(12),
    paddingVertical: z(4),
    borderRadius: 999,
    backgroundColor: 'rgba(0,212,170,0.2)',
    borderWidth: 1,
    borderColor: 'rgba(0,212,170,0.3)',
    marginBottom: z(12),
  },
  successPillCheck: {
    color: colors.accent,
    fontSize: z(12),
    fontWeight: '800',
  },
  successPillText: {
    color: colors.accent,
    fontSize: z(14),
    fontWeight: '500',
  },
  heroTitle: {
    color: '#ffffff',
    fontSize: z(24),
    fontWeight: '500',
  },
  body: {
    paddingHorizontal: z(32),
    paddingTop: z(32),
    paddingBottom: z(32),
  },
  section: {
    color: '#8e95a5',
    textTransform: 'uppercase',
    letterSpacing: z(1.4),
    fontSize: z(14),
    fontWeight: '500',
    marginBottom: z(8),
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingBottom: z(16),
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#2a2e39',
  },
  rowLabel: {
    color: '#8e95a5',
    fontSize: z(14),
    fontWeight: '500',
  },
  rowValue: {
    color: '#d1d5db',
    fontSize: z(14),
    fontWeight: '400',
    flexShrink: 1,
    textAlign: 'right',
    marginLeft: z(12),
  },
  mono: {
    fontFamily: 'monospace',
  },
  bottomRow: {
    marginTop: z(24),
    paddingTop: z(16),
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
  },
  payLabel: {
    color: '#8e95a5',
    fontSize: z(16),
    fontWeight: '500',
  },
  payValue: {
    color: '#e2e4e9',
    fontSize: z(30),
    fontWeight: '500',
  },
  footer: {
    paddingHorizontal: z(32),
    paddingBottom: z(32),
    paddingTop: 0,
    marginTop: z(16),
  },
  primaryBtn: {
    height: z(56),
    borderRadius: z(radius.md),
    backgroundColor: '#252834',
    borderTopWidth: 1,
    borderTopColor: '#4a5060',
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryText: {
    color: '#e2e4e9',
    fontSize: z(18),
    fontWeight: '700',
  },
  });
}
