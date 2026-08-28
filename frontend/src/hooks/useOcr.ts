import { useState, useCallback } from 'react';
import Tesseract from 'tesseract.js';

export interface UseOcrOptions {
  lang?: string;
  onProgress?: (progress: number) => void;
  onResult?: (text: string) => void;
  onError?: (error: string) => void;
}

export interface UseOcrReturn {
  isRecognizing: boolean;
  progress: number;
  recognizedText: string;
  error: string | null;
  recognizeImage: (imageFile: File | string) => Promise<string>;
  reset: () => void;
}

export function useOcr(options: UseOcrOptions = {}): UseOcrReturn {
  const [isRecognizing, setIsRecognizing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [recognizedText, setRecognizedText] = useState('');
  const [error, setError] = useState<string | null>(null);

  const recognizeImage = useCallback(async (imageFile: File | string): Promise<string> => {
    setIsRecognizing(true);
    setProgress(0);
    setError(null);
    setRecognizedText('');

    try {
      const lang = options.lang || 'chi_sim+eng';

      const result = await Tesseract.recognize(imageFile, lang, {
        logger: (m: any) => {
          if (m.status === 'recognizing text') {
            const prog = Math.round(m.progress * 100);
            setProgress(prog);
            options.onProgress?.(prog);
          }
        },
      });

      const text = result.data.text.trim();
      setRecognizedText(text);
      options.onResult?.(text);
      return text;
    } catch (err: any) {
      const errorMessage = err?.message || 'OCR识别失败';
      setError(errorMessage);
      options.onError?.(errorMessage);
      throw err;
    } finally {
      setIsRecognizing(false);
    }
  }, [options]);

  const reset = useCallback(() => {
    setRecognizedText('');
    setProgress(0);
    setError(null);
  }, []);

  return {
    isRecognizing,
    progress,
    recognizedText,
    error,
    recognizeImage,
    reset,
  };
}
