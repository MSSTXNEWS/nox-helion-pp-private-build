/* NOX · голосовой слой · хаптика: navigator.vibrate с визуальным фолбэком.
   iOS Safari вибрацию не поддерживает (MOB-123/134): тогда вызывается onFallback, UI мигает кнопкой. */
import { hapticPattern } from './pure.js';

export function createHaptics({ nav = globalThis.navigator, onFallback } = {}) {
  const can = !!nav && typeof nav.vibrate === 'function';
  return {
    supported: can,
    buzz(kind) {
      const pattern = hapticPattern(kind);
      if (!pattern) return { via: 'none' };
      if (can) {
        try {
          if (nav.vibrate(pattern)) return { via: 'vibrate' };
        } catch { /* вибрация запрещена политикой — падаем в фолбэк */ }
      }
      onFallback?.(kind, pattern);
      return { via: 'visual' };
    },
  };
}
