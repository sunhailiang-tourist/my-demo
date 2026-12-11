import { useEffect, useMemo, useRef, useState } from 'react';
import { Animated, Pressable, StyleSheet, Text, View } from 'react-native';

import type { AppInfo, Order } from '../domain/types';
import { colors } from '../tokens/colors';
import { radius } from '../tokens/radius';
import { createTimelineTrace, maybePrintTimelineTrace, recordTimelineEvent } from '../animation/timeline';
import { paymentSuccessTimeline } from '../animation/successTimeline';

type Props = {
  order: Order;
  app: AppInfo;
  onBackToHome: () => void;
  onViewOrder: () => void;
};

export function PaymentSuccessScreen({ order, onBackToHome, onViewOrder }: Props) {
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

  return (
    <View style={styles.root}>
      <View style={styles.topBar}>
        <Text style={styles.topHint}>PAYMENT STATUS</Text>
      </View>

      <View style={styles.center}>
        <View style={{ width: 420 }}>
          <Animated.View
            style={[
              styles.iconWrap,
              { transform: [{ scale: iconScale }], opacity: iconOpacity },
            ]}
          >
            <View style={styles.glow} />
            <View style={styles.iconCircle}>
              <Text style={styles.check}>✓</Text>
            </View>
          </Animated.View>

          <Animated.View style={[styles.titleWrap, { opacity: contentOpacity }]}>
            <Text style={styles.title}>Payment Successful</Text>
            <Text style={styles.amount}>¥{order.amount.toFixed(2)}</Text>
          </Animated.View>

          <Animated.View style={[styles.card, { opacity: contentOpacity }]}>
            <Text style={styles.cardTitle}>Order Summary</Text>
            <Row label="Order number" value={order.orderNumber} mono />
            <Row label="交易时间" value={`${dateStr} ${timeStr}`} />
            <Row label="Payment method" value="扫码支付" />
            <Row label="Transaction" value="已完成" accent />
          </Animated.View>

          <View style={{ gap: 12 }}>
            <Pressable onPress={onViewOrder} style={styles.primary}>
              <Text style={styles.primaryText}>VIEW ORDER DETAIL</Text>
            </Pressable>
            <Pressable onPress={onBackToHome} style={styles.secondary}>
              <Text style={styles.secondaryText}>BACK TO DASHBOARD</Text>
            </Pressable>
          </View>
        </View>
      </View>

      <View style={styles.dots}>
        <View style={[styles.dot, { backgroundColor: colors.accent }]} />
        <View style={styles.dot} />
        <View style={styles.dot} />
        <View style={styles.dot} />
      </View>
    </View>
  );
}

function Row(props: { label: string; value: string; mono?: boolean; accent?: boolean }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{props.label}</Text>
      <Text
        style={[
          styles.rowValue,
          props.mono && styles.rowValueMono,
          props.accent && { color: colors.accent, fontWeight: '800' },
        ]}
      >
        {props.value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: '#1e2936',
  },
  topBar: {
    paddingHorizontal: 32,
    paddingTop: 24,
    paddingBottom: 8,
  },
  topHint: {
    color: 'rgba(255,255,255,0.6)',
    fontSize: 12,
    letterSpacing: 1.5,
  },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  iconWrap: {
    alignItems: 'center',
    marginBottom: 28,
  },
  glow: {
    position: 'absolute',
    width: 180,
    height: 180,
    borderRadius: 180,
    backgroundColor: 'rgba(0,212,170,0.25)',
  },
  iconCircle: {
    width: 96,
    height: 96,
    borderRadius: 96,
    backgroundColor: '#2a3d4f',
    borderWidth: 4,
    borderColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  check: {
    color: colors.accent,
    fontSize: 44,
    fontWeight: '900',
  },
  titleWrap: {
    alignItems: 'center',
    marginBottom: 24,
  },
  title: {
    color: '#ffffff',
    fontSize: 28,
    fontWeight: '700',
    marginBottom: 16,
  },
  amount: {
    color: colors.accent,
    fontSize: 44,
    fontWeight: '800',
  },
  card: {
    backgroundColor: 'rgba(42,61,79,0.5)',
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: 'rgba(58,77,95,0.5)',
    padding: 20,
    marginBottom: 24,
    gap: 10,
  },
  cardTitle: {
    color: colors.textMuted,
    fontSize: 12,
    letterSpacing: 1.5,
    textTransform: 'uppercase',
    marginBottom: 6,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  rowLabel: {
    color: colors.textMuted,
  },
  rowValue: {
    color: 'rgba(255,255,255,0.9)',
  },
  rowValueMono: {
    fontFamily: 'monospace',
  },
  primary: {
    height: 56,
    borderRadius: radius.lg,
    backgroundColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryText: {
    color: '#00120e',
    fontWeight: '900',
    letterSpacing: 1.2,
  },
  secondary: {
    height: 56,
    borderRadius: radius.lg,
    backgroundColor: 'rgba(42,61,79,0.5)',
    borderWidth: 1,
    borderColor: 'rgba(58,77,95,0.5)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  secondaryText: {
    color: 'rgba(255,255,255,0.9)',
    fontWeight: '800',
    letterSpacing: 0.8,
  },
  dots: {
    paddingBottom: 24,
    flexDirection: 'row',
    justifyContent: 'center',
    gap: 8,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 8,
    backgroundColor: '#3a4d5f',
  },
});

