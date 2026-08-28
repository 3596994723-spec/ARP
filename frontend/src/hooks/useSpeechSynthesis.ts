import { useState, useCallback, useRef, useEffect } from 'react';

export interface UseSpeechSynthesisOptions {
  lang?: string;
  rate?: number;
  pitch?: number;
  volume?: number;
  onEnd?: () => void;
  onStart?: () => void;
  onError?: (error: string) => void;
}

export interface UseSpeechSynthesisReturn {
  isSpeaking: boolean;
  isPaused: boolean;
  isSupported: boolean;
  voices: SpeechSynthesisVoice[];
  speak: (text: string, options?: Partial<UseSpeechSynthesisOptions>) => void;
  pause: () => void;
  resume: () => void;
  stop: () => void;
  error: string | null;
}

export function useSpeechSynthesis(options: UseSpeechSynthesisOptions = {}): UseSpeechSynthesisReturn {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [error, setError] = useState<string | null>(null);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  useEffect(() => {
    if (!supported) return;

    const loadVoices = () => {
      const availableVoices = window.speechSynthesis.getVoices();
      setVoices(availableVoices);
    };

    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;

    return () => {
      window.speechSynthesis.onvoiceschanged = null;
    };
  }, [supported]);

  const speak = useCallback((text: string, overrideOptions: Partial<UseSpeechSynthesisOptions> = {}) => {
    if (!supported || !text) return;

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = overrideOptions.lang || options.lang || 'zh-CN';
    utterance.rate = overrideOptions.rate || options.rate || 1;
    utterance.pitch = overrideOptions.pitch || options.pitch || 1;
    utterance.volume = overrideOptions.volume || options.volume || 1;

    const chineseVoice = voices.find(v => v.lang.startsWith('zh'));
    if (chineseVoice) {
      utterance.voice = chineseVoice;
    }

    utterance.onstart = () => {
      setIsSpeaking(true);
      setIsPaused(false);
      setError(null);
      options.onStart?.();
      overrideOptions.onStart?.();
    };

    utterance.onend = () => {
      setIsSpeaking(false);
      setIsPaused(false);
      options.onEnd?.();
      overrideOptions.onEnd?.();
    };

    utterance.onerror = (event) => {
      setIsSpeaking(false);
      setIsPaused(false);
      let errorMessage = '语音合成出错';
      const err = event.error as string;
      switch (err) {
        case 'canceled':
          errorMessage = '语音已取消';
          break;
        case 'interrupted':
          errorMessage = '语音被中断';
          break;
        case 'audio-busy':
          errorMessage = '音频设备繁忙';
          break;
        case 'not-allowed':
          errorMessage = '没有权限播放语音';
          break;
        default:
          errorMessage = `语音错误：${err}`;
      }
      setError(errorMessage);
      options.onError?.(errorMessage);
      overrideOptions.onError?.(errorMessage);
    };

    utteranceRef.current = utterance;
    window.speechSynthesis.speak(utterance);
  }, [supported, options, voices]);

  const pause = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.pause();
    setIsPaused(true);
  }, [supported]);

  const resume = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.resume();
    setIsPaused(false);
  }, [supported]);

  const stop = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
    setIsPaused(false);
  }, [supported]);

  return {
    isSpeaking,
    isPaused,
    isSupported: supported,
    voices,
    speak,
    pause,
    resume,
    stop,
    error,
  };
}
