export function KTVIcon() {
  return (
    <svg className="w-20 h-20" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="ktvGlow" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#818cf8" />
          <stop offset="100%" stopColor="#2dd4bf" />
        </linearGradient>
        <linearGradient id="ktvBase" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#94a3b8" />
          <stop offset="100%" stopColor="#475569" />
        </linearGradient>
      </defs>
      <circle cx="50" cy="50" r="30" fill="url(#ktvGlow)" opacity="0.1" />
      <rect x="35" y="25" width="30" height="50" rx="15" fill="url(#ktvBase)" opacity="0.2" />
      <path d="M40 45a10 10 0 0 0 20 0v-10a10 10 0 0 0-20 0v10z" stroke="url(#ktvGlow)" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M30 45a20 20 0 0 0 40 0" stroke="url(#ktvGlow)" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" opacity="0.8" />
      <line x1="50" y1="65" x2="50" y2="75" stroke="url(#ktvGlow)" strokeWidth="3" strokeLinecap="round" opacity="0.8" />
      <line x1="40" y1="75" x2="60" y2="75" stroke="url(#ktvGlow)" strokeWidth="3" strokeLinecap="round" opacity="0.8" />
      <circle cx="42" cy="35" r="2" fill="#fff" opacity="0.5" />
      <circle cx="58" cy="35" r="2" fill="#fff" opacity="0.5" />
    </svg>
  );
}

export function GameIcon() {
  return (
    <svg className="w-20 h-20" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="gameGlow" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#818cf8" />
          <stop offset="100%" stopColor="#2dd4bf" />
        </linearGradient>
        <linearGradient id="gameBase" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#94a3b8" />
          <stop offset="100%" stopColor="#475569" />
        </linearGradient>
      </defs>
      <circle cx="50" cy="50" r="30" fill="url(#gameGlow)" opacity="0.1" />
      <rect x="20" y="30" width="60" height="40" rx="20" fill="url(#gameBase)" opacity="0.2" />
      <rect x="25" y="35" width="50" height="30" rx="15" stroke="url(#gameGlow)" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
      <line x1="35" y1="50" x2="45" y2="50" stroke="url(#gameGlow)" strokeWidth="3" strokeLinecap="round" />
      <line x1="40" y1="45" x2="40" y2="55" stroke="url(#gameGlow)" strokeWidth="3" strokeLinecap="round" />
      <circle cx="60" cy="55" r="3" fill="url(#gameGlow)" />
      <circle cx="65" cy="45" r="3" fill="url(#gameGlow)" />
      <circle cx="58" cy="48" r="2" fill="#fff" opacity="0.5" />
      <circle cx="67" cy="52" r="2" fill="#fff" opacity="0.5" />
    </svg>
  );
}

export function AromaIcon() {
  // High-fidelity glowing tech diffuser bottle
  return (
    <svg className="w-32 h-32" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="bottleBase" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#333745" />
          <stop offset="100%" stopColor="#1a1c23" />
        </linearGradient>
        <linearGradient id="bottleGlow" x1="0%" y1="100%" x2="0%" y2="0%">
          <stop offset="0%" stopColor="#2dd4bf" />
          <stop offset="50%" stopColor="#6366f1" />
          <stop offset="100%" stopColor="transparent" />
        </linearGradient>
        <linearGradient id="bottleTop" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#d1d5db" />
          <stop offset="100%" stopColor="#4b5563" />
        </linearGradient>
        <radialGradient id="centerGlow" cx="50%" cy="80%" r="50%">
          <stop offset="0%" stopColor="#2dd4bf" stopOpacity="0.8" />
          <stop offset="100%" stopColor="transparent" stopOpacity="0" />
        </radialGradient>
      </defs>
      
      {/* Outer shadow/glow */}
      <ellipse cx="60" cy="95" rx="40" ry="10" fill="#14b8a6" opacity="0.15" filter="blur(6px)" />

      {/* Glass Body - Wider at base, narrow at top */}
      <path d="M25 50 L32 90 C32 98 88 98 88 90 L95 50 Z" fill="url(#bottleGlow)" opacity="0.3" />
      <path d="M25 50 L32 90 C32 98 88 98 88 90 L95 50 Z" fill="url(#centerGlow)" opacity="0.7" />
      
      {/* Internal glowing core */}
      <path d="M45 50 L40 85 C40 88 80 88 80 85 L75 50 Z" fill="url(#bottleGlow)" opacity="0.9" />
      <ellipse cx="60" cy="85" rx="22" ry="4" fill="#2dd4bf" opacity="1" />
      <ellipse cx="60" cy="85" rx="10" ry="2" fill="#fff" opacity="0.8" />
      
      {/* Dark Base */}
      <path d="M32 87 C32 97 88 97 88 87 L86 97 C86 103 34 103 34 97 Z" fill="url(#bottleBase)" />
      
      {/* Text on base */}
      <text x="60" y="94" fill="#9ca3af" fontSize="4.5" fontFamily="sans-serif" textAnchor="middle" letterSpacing="1">T TORRAS</text>

      {/* Blue LED indicator on base */}
      <rect x="56" y="98" width="8" height="1.5" rx="0.5" fill="#2dd4bf" />

      {/* Top Cap */}
      <ellipse cx="60" cy="50" rx="35" ry="8" fill="url(#bottleTop)" />
      <path d="M25 50 L27 42 C27 34 93 34 93 42 L95 50 Z" fill="url(#bottleTop)" />
      
      {/* Top cap ribs */}
      <path d="M35 40 L35 50 M45 38 L45 51 M55 37 L55 52 M65 37 L65 52 M75 38 L75 51 M85 40 L85 50" stroke="#374151" strokeWidth="1.5" opacity="0.4" />
      
      <ellipse cx="60" cy="40" rx="28" ry="5" fill="#e5e7eb" />
      <ellipse cx="60" cy="39" rx="18" ry="3" fill="#9ca3af" />
    </svg>
  );
}

export function SmartDriveIcon() {
  return (
    <svg className="w-20 h-20" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="driveGlow" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#818cf8" />
          <stop offset="100%" stopColor="#2dd4bf" />
        </linearGradient>
        <linearGradient id="driveBase" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#94a3b8" />
          <stop offset="100%" stopColor="#475569" />
        </linearGradient>
      </defs>
      <circle cx="50" cy="50" r="30" fill="url(#driveGlow)" opacity="0.1" />
      <rect x="25" y="35" width="50" height="30" rx="5" fill="url(#driveBase)" opacity="0.2" />
      <path d="M30 65 L40 45 L60 45 L70 65" stroke="url(#driveGlow)" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" opacity="0.8" />
      <path d="M25 65 h50" stroke="url(#driveGlow)" strokeWidth="3" strokeLinecap="round" />
      <circle cx="50" cy="45" r="5" fill="url(#driveGlow)" />
      <line x1="50" y1="45" x2="50" y2="35" stroke="url(#driveGlow)" strokeWidth="3" strokeLinecap="round" />
      <circle cx="50" cy="35" r="2" fill="#fff" opacity="0.8" />
      <circle cx="35" cy="55" r="2" fill="#fff" opacity="0.5" />
      <circle cx="65" cy="55" r="2" fill="#fff" opacity="0.5" />
    </svg>
  );
}
