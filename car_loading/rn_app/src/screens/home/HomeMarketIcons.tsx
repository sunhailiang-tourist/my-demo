import { useId } from 'react';
import Svg, {
  Circle,
  Defs,
  Ellipse,
  Line,
  LinearGradient,
  Path,
  RadialGradient,
  Rect,
  Stop,
  Text as SvgText,
} from 'react-native-svg';

export function CategoryMusicIcon({ color = 'currentColor' }: { color?: string }) {
  return (
    <Svg width={16} height={16} viewBox="0 0 24 24" fill="none">
      <Path
        d="M9 18V5l12-2v13"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Circle cx={6} cy={18} r={3} stroke={color} strokeWidth={2} />
      <Circle cx={18} cy={16} r={3} stroke={color} strokeWidth={2} />
    </Svg>
  );
}

export function CategoryAtmosphereIcon({ color = 'currentColor' }: { color?: string }) {
  return (
    <Svg width={18} height={18} viewBox="0 0 24 24" fill="none">
      <Path
        d="M12 21a9 9 0 0 1-9-9 9 9 0 0 1 9-9 9 9 0 0 1 9 9 9 9 0 0 1-9 9z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Path
        d="M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0 -4 0"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Path d="M12 14v7M10 12h-7M14 12h7" stroke={color} strokeWidth={2} strokeLinecap="round" />
    </Svg>
  );
}

export function CategoryGameIcon({ color = 'currentColor' }: { color?: string }) {
  return (
    <Svg width={18} height={18} viewBox="0 0 24 24" fill="none">
      <Rect x={2} y={6} width={20} height={12} rx={2} stroke={color} strokeWidth={2} />
      <Path d="M6 12h4M8 10v4" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Circle cx={15} cy={13} r={1} fill={color} />
      <Circle cx={18} cy={11} r={1} fill={color} />
    </Svg>
  );
}

export function SettingsGearIcon({ color = '#888d9a' }: { color?: string }) {
  return (
    <Svg width={24} height={24} viewBox="0 0 24 24" fill="none">
      <Path
        d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Circle cx={12} cy={12} r={3} stroke={color} strokeWidth={2} />
    </Svg>
  );
}

export function EmptyDetailIcon({ color = '#6b7280' }: { color?: string }) {
  return (
    <Svg width={80} height={80} viewBox="0 0 24 24" fill="none" opacity={0.2}>
      <Path
        d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122"
        stroke={color}
        strokeWidth={1}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}

export function HomeAppMarketIcon({ appId, size = 80 }: { appId: string; size?: number }) {
  switch (appId) {
    case 'ktv':
      return <KTVIcon size={size} />;
    case 'game':
      return <GameIcon size={size} />;
    case 'aroma':
      return <AromaIcon size={Math.round(size * 1.28)} />;
    case 'smartdrive':
      return <SmartDriveIcon size={size} />;
    default:
      return null;
  }
}

function KTVIcon({ size }: { size: number }) {
  const uid = useId().replace(/:/g, '');
  const g1 = `ktvGlow_${uid}`;
  const g2 = `ktvBase_${uid}`;
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none">
      <Defs>
        <LinearGradient id={g1} x1="0%" y1="0%" x2="0%" y2="100%">
          <Stop offset="0%" stopColor="#818cf8" />
          <Stop offset="100%" stopColor="#2dd4bf" />
        </LinearGradient>
        <LinearGradient id={g2} x1="0%" y1="0%" x2="100%" y2="100%">
          <Stop offset="0%" stopColor="#94a3b8" />
          <Stop offset="100%" stopColor="#475569" />
        </LinearGradient>
      </Defs>
      <Circle cx={50} cy={50} r={30} fill={`url(#${g1})`} opacity={0.1} />
      <Rect x={35} y={25} width={30} height={50} rx={15} fill={`url(#${g2})`} opacity={0.2} />
      <Path
        d="M40 45a10 10 0 0 0 20 0v-10a10 10 0 0 0-20 0v10z"
        stroke={`url(#${g1})`}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Path
        d="M30 45a20 20 0 0 0 40 0"
        stroke={`url(#${g1})`}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
        opacity={0.8}
      />
      <Line x1={50} y1={65} x2={50} y2={75} stroke={`url(#${g1})`} strokeWidth={3} strokeLinecap="round" opacity={0.8} />
      <Line x1={40} y1={75} x2={60} y2={75} stroke={`url(#${g1})`} strokeWidth={3} strokeLinecap="round" opacity={0.8} />
      <Circle cx={42} cy={35} r={2} fill="#fff" opacity={0.5} />
      <Circle cx={58} cy={35} r={2} fill="#fff" opacity={0.5} />
    </Svg>
  );
}

function GameIcon({ size }: { size: number }) {
  const uid = useId().replace(/:/g, '');
  const g1 = `gameGlow_${uid}`;
  const g2 = `gameBase_${uid}`;
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none">
      <Defs>
        <LinearGradient id={g1} x1="0%" y1="0%" x2="0%" y2="100%">
          <Stop offset="0%" stopColor="#818cf8" />
          <Stop offset="100%" stopColor="#2dd4bf" />
        </LinearGradient>
        <LinearGradient id={g2} x1="0%" y1="0%" x2="100%" y2="100%">
          <Stop offset="0%" stopColor="#94a3b8" />
          <Stop offset="100%" stopColor="#475569" />
        </LinearGradient>
      </Defs>
      <Circle cx={50} cy={50} r={30} fill={`url(#${g1})`} opacity={0.1} />
      <Rect x={20} y={30} width={60} height={40} rx={20} fill={`url(#${g2})`} opacity={0.2} />
      <Rect
        x={25}
        y={35}
        width={50}
        height={30}
        rx={15}
        stroke={`url(#${g1})`}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <Line x1={35} y1={50} x2={45} y2={50} stroke={`url(#${g1})`} strokeWidth={3} strokeLinecap="round" />
      <Line x1={40} y1={45} x2={40} y2={55} stroke={`url(#${g1})`} strokeWidth={3} strokeLinecap="round" />
      <Circle cx={60} cy={55} r={3} fill={`url(#${g1})`} />
      <Circle cx={65} cy={45} r={3} fill={`url(#${g1})`} />
      <Circle cx={58} cy={48} r={2} fill="#fff" opacity={0.5} />
      <Circle cx={67} cy={52} r={2} fill="#fff" opacity={0.5} />
    </Svg>
  );
}

function AromaIcon({ size }: { size: number }) {
  const uid = useId().replace(/:/g, '');
  const bottleBase = `bottleBase_${uid}`;
  const bottleGlow = `bottleGlow_${uid}`;
  const bottleTop = `bottleTop_${uid}`;
  const centerGlow = `centerGlow_${uid}`;
  return (
    <Svg width={size} height={size} viewBox="0 0 120 120" fill="none">
      <Defs>
        <LinearGradient id={bottleBase} x1="0%" y1="0%" x2="0%" y2="100%">
          <Stop offset="0%" stopColor="#333745" />
          <Stop offset="100%" stopColor="#1a1c23" />
        </LinearGradient>
        <LinearGradient id={bottleGlow} x1="0%" y1="100%" x2="0%" y2="0%">
          <Stop offset="0%" stopColor="#2dd4bf" />
          <Stop offset="50%" stopColor="#6366f1" />
          <Stop offset="100%" stopColor="transparent" />
        </LinearGradient>
        <LinearGradient id={bottleTop} x1="0%" y1="0%" x2="0%" y2="100%">
          <Stop offset="0%" stopColor="#d1d5db" />
          <Stop offset="100%" stopColor="#4b5563" />
        </LinearGradient>
        <RadialGradient id={centerGlow} cx="50%" cy="80%" rx="50%" ry="50%" fx="50%" fy="80%">
          <Stop offset="0%" stopColor="#2dd4bf" stopOpacity={0.8} />
          <Stop offset="100%" stopColor="transparent" stopOpacity={0} />
        </RadialGradient>
      </Defs>
      <Ellipse cx={60} cy={95} rx={40} ry={10} fill="#14b8a6" opacity={0.15} />
      <Path d="M25 50 L32 90 C32 98 88 98 88 90 L95 50 Z" fill={`url(#${bottleGlow})`} opacity={0.3} />
      <Path d="M25 50 L32 90 C32 98 88 98 88 90 L95 50 Z" fill={`url(#${centerGlow})`} opacity={0.7} />
      <Path d="M45 50 L40 85 C40 88 80 88 80 85 L75 50 Z" fill={`url(#${bottleGlow})`} opacity={0.9} />
      <Ellipse cx={60} cy={85} rx={22} ry={4} fill="#2dd4bf" opacity={1} />
      <Ellipse cx={60} cy={85} rx={10} ry={2} fill="#fff" opacity={0.8} />
      <Path d="M32 87 C32 97 88 97 88 87 L86 97 C86 103 34 103 34 97 Z" fill={`url(#${bottleBase})`} />
      <SvgText
        x={60}
        y={94}
        fill="#9ca3af"
        fontSize={4.5}
        fontFamily="System"
        textAnchor="middle"
        letterSpacing={1}
      >
        T TORRAS
      </SvgText>
      <Rect x={56} y={98} width={8} height={1.5} rx={0.5} fill="#2dd4bf" />
      <Ellipse cx={60} cy={50} rx={35} ry={8} fill={`url(#${bottleTop})`} />
      <Path d="M25 50 L27 42 C27 34 93 34 93 42 L95 50 Z" fill={`url(#${bottleTop})`} />
      <Path
        d="M35 40 L35 50 M45 38 L45 51 M55 37 L55 52 M65 37 L65 52 M75 38 L75 51 M85 40 L85 50"
        stroke="#374151"
        strokeWidth={1.5}
        opacity={0.4}
      />
      <Ellipse cx={60} cy={40} rx={28} ry={5} fill="#e5e7eb" />
      <Ellipse cx={60} cy={39} rx={18} ry={3} fill="#9ca3af" />
    </Svg>
  );
}

function SmartDriveIcon({ size }: { size: number }) {
  const uid = useId().replace(/:/g, '');
  const g1 = `driveGlow_${uid}`;
  const g2 = `driveBase_${uid}`;
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none">
      <Defs>
        <LinearGradient id={g1} x1="0%" y1="0%" x2="0%" y2="100%">
          <Stop offset="0%" stopColor="#818cf8" />
          <Stop offset="100%" stopColor="#2dd4bf" />
        </LinearGradient>
        <LinearGradient id={g2} x1="0%" y1="0%" x2="100%" y2="100%">
          <Stop offset="0%" stopColor="#94a3b8" />
          <Stop offset="100%" stopColor="#475569" />
        </LinearGradient>
      </Defs>
      <Circle cx={50} cy={50} r={30} fill={`url(#${g1})`} opacity={0.1} />
      <Rect x={25} y={35} width={50} height={30} rx={5} fill={`url(#${g2})`} opacity={0.2} />
      <Path
        d="M30 65 L40 45 L60 45 L70 65"
        stroke={`url(#${g1})`}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
        opacity={0.8}
      />
      <Path d="M25 65 h50" stroke={`url(#${g1})`} strokeWidth={3} strokeLinecap="round" />
      <Circle cx={50} cy={45} r={5} fill={`url(#${g1})`} />
      <Line x1={50} y1={45} x2={50} y2={35} stroke={`url(#${g1})`} strokeWidth={3} strokeLinecap="round" />
      <Circle cx={50} cy={35} r={2} fill="#fff" opacity={0.8} />
      <Circle cx={35} cy={55} r={2} fill="#fff" opacity={0.5} />
      <Circle cx={65} cy={55} r={2} fill="#fff" opacity={0.5} />
    </Svg>
  );
}
