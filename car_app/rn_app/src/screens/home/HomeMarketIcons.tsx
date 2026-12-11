import Svg, { Circle, Path, Rect } from 'react-native-svg';

export function CategoryMusicIcon({ color = 'currentColor' }: { color?: string }) {
  return (
    <Svg pointerEvents="none" width={16} height={16} viewBox="0 0 24 24" fill="none">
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
    <Svg pointerEvents="none" width={18} height={18} viewBox="0 0 24 24" fill="none">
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
    <Svg pointerEvents="none" width={18} height={18} viewBox="0 0 24 24" fill="none">
      <Rect x={2} y={6} width={20} height={12} rx={2} stroke={color} strokeWidth={2} />
      <Path d="M6 12h4M8 10v4" stroke={color} strokeWidth={2} strokeLinecap="round" />
      <Circle cx={15} cy={13} r={1} fill={color} />
      <Circle cx={18} cy={11} r={1} fill={color} />
    </Svg>
  );
}

export function SettingsGearIcon({ color = '#888d9a' }: { color?: string }) {
  return (
    <Svg pointerEvents="none" width={24} height={24} viewBox="0 0 24 24" fill="none">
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
    <Svg pointerEvents="none" width={80} height={80} viewBox="0 0 24 24" fill="none" opacity={0.2}>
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
