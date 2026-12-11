import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import type { AppInfo, Order } from '../domain/types';
import { colors } from '../tokens/colors';
import { radius } from '../tokens/radius';

type Props = {
  order: Order;
  app: AppInfo;
  onBack: () => void;
};

export function OrderDetailScreen({ order, app, onBack }: Props) {
  const date = new Date(order.createdAtMs);
  const dateStr = date.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' });
  const timeStr = date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });

  return (
    <View style={styles.root}>
      <View style={styles.header}>
        <Pressable onPress={onBack} style={styles.back}>
          <Text style={styles.backText}>‹</Text>
        </Pressable>
        <Text style={styles.title}>JDO BYOD 订单详情</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.card}>
          <View style={styles.hero}>
            <Image source={{ uri: app.requiredDevice.image }} style={styles.heroImage} resizeMode="cover" />
            <View style={styles.heroOverlay} />
            <View style={styles.heroText}>
              <View style={styles.successPill}>
                <Text style={styles.successPillText}>交易成功</Text>
              </View>
              <Text style={styles.heroTitle}>{app.requiredDevice.name}</Text>
            </View>
          </View>

          <View style={styles.body}>
            <Text style={styles.section}>订单信息</Text>
            <Row label="订单编号" value={order.orderNumber} mono />
            <Row label="交易时间" value={`${dateStr} ${timeStr}`} />
            <Row label="支付方式" value={order.paymentMethod === 'wechat' ? '微信支付' : '支付宝'} />
            <Row label="激活应用" value={`${app.icon} ${app.name}`} />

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

function Row(props: { label: string; value: string; mono?: boolean }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{props.label}</Text>
      <Text style={[styles.rowValue, props.mono && styles.mono]}>{props.value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.surface1,
  },
  header: {
    paddingHorizontal: 24,
    paddingTop: 12,
    paddingBottom: 12,
    flexDirection: 'row',
    alignItems: 'center',
  },
  back: {
    width: 40,
    height: 40,
    borderRadius: 999,
    alignItems: 'center',
    justifyContent: 'center',
  },
  backText: {
    color: colors.textMuted,
    fontSize: 28,
    fontWeight: '800',
  },
  title: {
    flex: 1,
    textAlign: 'center',
    color: '#e2e4e9',
    fontSize: 20,
    fontWeight: '600',
    letterSpacing: 0.8,
  },
  scroll: {
    paddingHorizontal: 24,
    paddingBottom: 24,
    alignItems: 'center',
  },
  card: {
    width: 640,
    borderRadius: radius.xl,
    backgroundColor: '#1a1c25',
    borderWidth: 1,
    borderColor: '#3b4050',
    overflow: 'hidden',
  },
  hero: {
    height: 220,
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
    left: 24,
    right: 24,
    bottom: 18,
  },
  successPill: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: 'rgba(0,212,170,0.16)',
    borderWidth: 1,
    borderColor: 'rgba(0,212,170,0.28)',
    marginBottom: 10,
  },
  successPillText: {
    color: colors.accent,
    fontWeight: '800',
  },
  heroTitle: {
    color: '#ffffff',
    fontSize: 22,
    fontWeight: '700',
  },
  body: {
    padding: 24,
    gap: 14,
  },
  section: {
    color: '#8e95a5',
    textTransform: 'uppercase',
    letterSpacing: 1.4,
    fontWeight: '700',
    marginBottom: 6,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingBottom: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#2a2e39',
  },
  rowLabel: {
    color: '#8e95a5',
  },
  rowValue: {
    color: '#d1d5db',
  },
  mono: {
    fontFamily: 'monospace',
  },
  bottomRow: {
    marginTop: 6,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
  },
  payLabel: {
    color: '#8e95a5',
    fontSize: 16,
  },
  payValue: {
    color: '#e2e4e9',
    fontSize: 30,
    fontWeight: '700',
  },
  footer: {
    padding: 24,
    paddingTop: 0,
  },
  primaryBtn: {
    height: 56,
    borderRadius: radius.md,
    backgroundColor: '#252834',
    borderTopWidth: 1,
    borderTopColor: '#4a5060',
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryText: {
    color: '#e2e4e9',
    fontSize: 18,
    fontWeight: '700',
  },
});

