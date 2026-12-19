/* NOX · голосовой слой · конфигурация (MOB-119…123).
   Все значения, которых нет в данных владельца, помечены OWNER и не выдуманы. */
const W = (typeof window !== 'undefined' && window.NOX_VOICE_CFG) || {};

export const VOICE_CFG = Object.freeze({
  /* Версия @ricky0123/vad-web. Канон VOI-014 / V03 = 0.0.31.
     Проверено 19.12.2026: `npm view @ricky0123/vad-web dist-tags` → latest 0.0.31 (0.0.22 существует, но не latest). */
  VAD_VERSION: '0.0.31',
  /* Самохостинг (без CDN, канон LOCAL_ONLY). Ожидаемая раскладка каталога:
       package.json            — из npm-пакета (нужен для проверки версии)
       dist/bundle.min.js      — UMD-бандл, создаёт window.vad
       dist/silero_vad_v5.onnx — модель (см. VAD_MODEL), dist/vad.worklet.bundle.min.js
       ort/ort.min.js + *.wasm — onnxruntime-web (зависимость vad-web, в npm-пакете vad-web НЕ лежит) */
  VAD_BASE: W.vadBase || '/vendor/vad-web/',
  VAD_MODEL: 'v5',                 // файлы моделей: legacy | v5 | v6 (порог/модель — OWNER, см. MOB-120)
  /* Эндпоинты из инвентаря (inventory.json 3.5.1 и 3.5.x): /stt/transcribe, /tts/session, /voice/barge — помечены [П].
     Живой контракт на K1 (features/voice/voice.py) НЕ подтверждён: клиент обязан уйти в HOLD на 404/405/501. */
  STT_PATH: W.sttPath || '/stt/transcribe',
  TTS_PATH: W.ttsPath || '/tts/session',
  BARGE_PATH: W.bargePath || '/voice/barge',
  TTS_VOICE: W.ttsVoice || null,   // OWNER: выбор мужского голоса (Kokoro | Piper | Qwen3-TTS) — не выбран
  TARGET_RATE: 16000,              // Whisper/Silero ожидают 16 кГц
  VAD_RATE: 16000,                 // vad-web отдаёт onSpeechEnd уже на 16 кГц
  SWIPE_CANCEL_PX: 64,             // свайп влево от кнопки = отмена (MOB-119); порог — предложение
  MIN_RECORD_MS: 250,              // короче — отбрасываем без запроса к STT (предложение)
  TIMEOUT_MS: Object.freeze({ stt: 20000, tts: 30000, barge: 5000 }),
});
