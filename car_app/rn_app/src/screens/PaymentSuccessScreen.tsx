import { useEffect, useMemo, useRef } from 'react';
import { Animated, Pressable, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import Svg, { Defs, LinearGradient as SvgLinearGradient, Stop, Text as SvgText } from 'react-native-svg';

import type { AppInfo, Order } from '../domain/types';
import { radius } from '../tokens/radius';
import { createTimelineTrace, maybePrintTimelineTrace, recordTimelineEvent } from '../animation/timeline';
import { paymentSuccessTimeline } from '../animation/successTimeline';
import { computeDesignScale } from '../layout/designScale';

/** 成功页背景 — 铺满全屏（含设计画布外 letterbox 区域） */
const SUCCESS_BG = '#1a222c';

/** 成功页核心内容基准缩放（×0.75），再整体放大约 43%（+30% 后再 +10%）以适配大屏占比。 */
const SUCCESS_SHRINK = 0.75;
const SUCCESS_CONTENT_BOOST = 1.43;

/** 与 web `PaymentSuccessNew.tsx` 一致：金额与主按钮渐变 */
const GRADIENT_START = '#00d4aa';
const GRADIENT_END = '#00a0ff';

type Props = {
  order: Order;
  app: AppInfo;
  onBackToHome: () => void;
  onViewOrder: () => void;
};

export function PaymentSuccessScreen({ order, app, onBackToHome, onViewOrder }: Props) {
  const { width: winW, height: winH } = useWindowDimensions();
  const stageScale = computeDesignScale(winW, winH);
  // Success screen is already visually shrunk vs baseline; on scaled-up stages relax it back toward 1.
  const relax = stageScale > 1 ? Math.min(1, (stageScale - 1) / 0.333) : 0;
  const shrinkEffective =
    (SUCCESS_SHRINK + (1 - SUCCESS_SHRINK) * relax) * SUCCESS_CONTENT_BOOST;
  const s = (n: number) => Math.round(n * shrinkEffective * 100) / 100;
  const styles = useMemo(() => makeStyles(s), [s]);
  const traceRef = useRef(createTimelineTrace('PaymentSuccessScreen'));
  const iconScale = useRef(new Animated.Value(0.9)).current;
  const iconOpacity = useRef(new Animated.Value(0)).current;
  const contentOpacity = useRef(new Animated.Value(0)).current;

  const stages = useMemo(() => paymentSuccessTimeline, []);

  useEffect(() => {
    recordTimelineEvent(traceRef.current, 'mount');

    const iconStage = stages.find((s) => s.stage_name === 'icon_in');
    const contentStage = stages.find((s) => s.stage_name === 'content_in');
    const iconDelay = iconStage?.start_delay_ms ?? 100;
    const iconDuration = iconStage?.duration_ms ?? 650;
    const contentDelay = contentStage?.start_delay_ms ?? 200;
    const contentDuration = contentStage?.duration_ms ?? 650;

    const iconTimer = setTimeout(() => {
      recordTimelineEvent(traceRef.current, 'icon_in.start');
      Animated.parallel([
        Animated.timing(iconScale, {
          toValue: 1,
          duration: iconDuration,
          useNativeDriver: true,
        }),
        Animated.timing(iconOpacity, {
          toValue: 1,
          duration: iconDuration,
          useNativeDriver: true,
        }),
      ]).start(() => recordTimelineEvent(traceRef.current, 'icon_in.end'));
    }, iconDelay);

    const contentTimer = setTimeout(() => {
      recordTimelineEvent(traceRef.current, 'content_in.start');
      Animated.timing(contentOpacity, {
        toValue: 1,
        duration: contentDuration,
        useNativeDriver: true,
      }).start(() => {
        recordTimelineEvent(traceRef.current, 'content_in.end');
        maybePrintTimelineTrace(traceRef.current);
      });
    }, contentDelay);

    return () => {
      clearTimeout(iconTimer);
      clearTimeout(contentTimer);
    };
  }, [contentOpacity, iconOpacity, iconScale, stages]);

  const date = new Date(order.createdAtMs);
  const dateStr = date.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' });
  const timeStr = date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  const paymentLabel = order.paymentMethod === 'wechat' ? '微信支付' : '支付宝';

  return (
    <View style={styles.root}>
      <View style={styles.center}>
        <View style={styles.coreColumn}>
          <Animated.View
            style={[
              styles.iconWrap,
              { transform: [{ scale: iconScale }], opacity: iconOpacity },
            ]}
          >
            <View style={styles.iconCircle}>
              <Text style={styles.check}>✓</Text>
            </View>
          </Animated.View>

          <Animated.View style={[styles.titleWrap, { opacity: contentOpacity }]}>
            <Text style={styles.title}>支付成功</Text>
            <GradientAmount text={`¥${order.amount.toFixed(2)}`} fontSize={s(48)} height={s(64)} />
          </Animated.View>

          <Animated.View style={[styles.card, { opacity: contentOpacity }]}>
            <Text style={styles.cardTitle}>订单摘要</Text>
            <Row styles={styles} label="订单编号" value={order.orderNumber} mono />
            <Row styles={styles} label="交易时间" value={`${dateStr} ${timeStr}`} />
            <Row styles={styles} label="支付方式" value={paymentLabel} />
            <Row styles={styles} label="购买应用" value={`${app.icon} ${app.name}`} />
            <TransactionRow styles={styles} />
          </Animated.View>

          <View style={styles.actions}>
            <Pressable onPress={onViewOrder} style={styles.primaryPress}>
              <LinearGradient
                colors={[GRADIENT_START, GRADIENT_END]}
                start={{ x: 0, y: 0.5 }}
                end={{ x: 1, y: 0.5 }}
                style={styles.primaryGradient}
              >
                <Text style={styles.primaryText}>查看订单详情</Text>
              </LinearGradient>
            </Pressable>
            <Pressable onPress={onBackToHome} style={styles.secondary}>
              <Text style={styles.secondaryText}>返回首页</Text>
            </Pressable>
          </View>
        </View>
      </View>
    </View>
  );
}

function Row(props: { styles: ReturnType<typeof makeStyles>; label: string; value: string; mono?: boolean }) {
  return (
    <View style={props.styles.row}>
      <Text style={props.styles.rowLabel}>{props.label}</Text>
      <Text style={[props.styles.rowValue, props.mono && props.styles.rowValueMono]}>{props.value}</Text>
    </View>
  );
}

function TransactionRow(props: { styles: ReturnType<typeof makeStyles> }) {
  return (
    <View style={props.styles.row}>
      <Text style={props.styles.rowLabel}>交易状态</Text>
      <View style={props.styles.transactionValue}>
        <View style={props.styles.transactionDot} />
        <Text style={props.styles.rowValueAccent}>已完成</Text>
      </View>
    </View>
  );
}

function GradientAmount(props: { text: string; fontSize: number; height: number }) {
  const w = 360;
  const h = props.height;
  const fs = props.fontSize;
  return (
    <View style={{ height: h, width: '100%', alignItems: 'center' }}>
      <Svg width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
        <Defs>
          <SvgLinearGradient id="successAmountGrad" x1="0" y1="0" x2={w} y2="0" gradientUnits="userSpaceOnUse">
            <Stop offset="0" stopColor={GRADIENT_START} />
            <Stop offset="1" stopColor={GRADIENT_END} />
          </SvgLinearGradient>
        </Defs>
        <SvgText
          fill="url(#successAmountGrad)"
          fontSize={fs}
          fontWeight="600"
          x={w / 2}
          y={h * 0.72}
          textAnchor="middle"
        >
          {props.text}
        </SvgText>
      </Svg>
    </View>
  );
}

function makeStyles(s: (n: number) => number) {
  return StyleSheet.create({
  root: {
    flex: 1,
    width: '100%',
    height: '100%',
    backgroundColor: SUCCESS_BG,
  },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: s(32),
    paddingVertical: s(40),
  },
  coreColumn: {
    width: s(420),
    alignSelf: 'center',
  },
  iconWrap: {
    alignItems: 'center',
    marginBottom: s(32),
    overflow: 'hidden',
  },
  iconCircle: {
    width: s(96),
    height: s(96),
    borderRadius: s(96),
    backgroundColor: '#1a222c',
    borderWidth: s(4),
    borderColor: GRADIENT_START,
    alignItems: 'center',
    justifyContent: 'center',
  },
  check: {
    color: GRADIENT_START,
    fontSize: s(44),
    fontWeight: '900',
  },
  titleWrap: {
    alignItems: 'center',
    marginBottom: s(32),
  },
  title: {
    color: '#ffffff',
    fontSize: s(30),
    fontWeight: '600',
    marginBottom: s(24),
  },
  card: {
    backgroundColor: 'rgba(42,61,79,0.5)',
    borderRadius: s(radius.xl),
    borderWidth: 1,
    borderColor: 'rgba(58,77,95,0.5)',
    padding: s(24),
    marginBottom: s(32),
    gap: s(12),
  },
  cardTitle: {
    color: '#c4ccd6',
    fontSize: s(12),
    letterSpacing: s(1.5),
    textTransform: 'uppercase',
    marginBottom: s(16),
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: s(8),
  },
  rowLabel: {
    flex: 1,
    flexShrink: 1,
    color: '#b8c2cf',
    fontSize: s(14),
    fontWeight: '400',
    marginRight: s(8),
  },
  rowValue: {
    flexShrink: 0,
    color: '#f2f5f9',
    fontSize: s(14),
    fontWeight: '500',
    textAlign: 'right',
  },
  rowValueMono: {
    fontFamily: 'monospace',
  },
  transactionValue: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: s(4),
  },
  transactionDot: {
    width: s(6),
    height: s(6),
    borderRadius: s(6),
    backgroundColor: GRADIENT_START,
  },
  rowValueAccent: {
    flexShrink: 0,
    color: GRADIENT_START,
    fontSize: s(14),
    fontWeight: '600',
  },
  actions: {
    gap: s(12),
  },
  primaryPress: {
    borderRadius: s(radius.lg),
    overflow: 'hidden',
  },
  primaryGradient: {
    height: s(56),
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryText: {
    color: '#ffffff',
    fontSize: s(16),
    fontWeight: '600',
    letterSpacing: s(1.2),
  },
  secondary: {
    height: s(56),
    borderRadius: s(radius.lg),
    backgroundColor: 'rgba(42,61,79,0.5)',
    borderWidth: 1,
    borderColor: 'rgba(58,77,95,0.5)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  secondaryText: {
    color: '#f2f5f9',
    fontSize: s(16),
    fontWeight: '600',
    letterSpacing: s(0.8),
  },
  });
}

