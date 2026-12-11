import { useEffect, useRef } from 'react';
import { Animated, Modal, StyleSheet, Text, View } from 'react-native';

import type { AppInfo } from '../../domain/types';
import { colors } from '../../tokens/colors';
import { radius } from '../../tokens/radius';

type Props = {
  app: AppInfo;
  onComplete: () => void;
};

export function AppLaunchModal({ app, onComplete }: Props) {
  const opacity = useRef(new Animated.Value(0)).current;
  const scale = useRef(new Animated.Value(0.96)).current;

  useEffect(() => {
    Animated.parallel([
      Animated.timing(opacity, { toValue: 1, duration: 250, useNativeDriver: true }),
      Animated.timing(scale, { toValue: 1, duration: 250, useNativeDriver: true }),
    ]).start();

    const t = setTimeout(() => onComplete(), 2000);
    return () => clearTimeout(t);
  }, [onComplete, opacity, scale]);

  return (
    <Modal transparent visible animationType="fade">
      <View style={styles.overlay}>
        <Animated.View style={[styles.card, { opacity, transform: [{ scale }] }]}>
          <View style={styles.iconBox}>
            <Text style={styles.icon}>{app.icon}</Text>
          </View>
          <Text style={styles.loading}>正在启动</Text>
          <Text style={styles.name}>{app.name}</Text>
          <View style={styles.dots}>
            <View style={[styles.dot, { opacity: 1 }]} />
            <View style={[styles.dot, { opacity: 0.8 }]} />
            <View style={[styles.dot, { opacity: 0.6 }]} />
          </View>
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.6)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  card: {
    alignItems: 'center',
    gap: 10,
  },
  iconBox: {
    width: 128,
    height: 128,
    borderRadius: radius.xl,
    borderWidth: 1,
    borderColor: 'rgba(0,212,170,0.3)',
    backgroundColor: '#0f1419',
    alignItems: 'center',
    justifyContent: 'center',
  },
  icon: {
    fontSize: 54,
  },
  loading: {
    color: 'rgba(255,255,255,0.9)',
    fontSize: 18,
  },
  name: {
    color: colors.accent,
    fontSize: 22,
    fontWeight: '700',
  },
  dots: {
    flexDirection: 'row',
    gap: 8,
    marginTop: 6,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 8,
    backgroundColor: colors.accent,
  },
});

