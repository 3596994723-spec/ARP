import { useEffect, useState, useCallback } from 'react';
import type { TourStep } from './tourSteps';

interface OnboardingOverlayProps {
  step: TourStep;
  onSkip: () => void;
}

interface SpotlightRect {
  top: number;
  left: number;
  width: number;
  height: number;
}

function OnboardingOverlay({ step, onSkip }: OnboardingOverlayProps) {
  const [spotlight, setSpotlight] = useState<SpotlightRect | null>(null);

  const isCentered = step.targetSelector === 'body';

  const updateSpotlight = useCallback(() => {
    if (isCentered) {
      setSpotlight(null);
      return;
    }

    const target = document.querySelector(step.targetSelector) as HTMLElement | null;
    if (!target) {
      setSpotlight(null);
      return;
    }

    const rect = target.getBoundingClientRect();
    const padding = 8;
    setSpotlight({
      top: rect.top - padding,
      left: rect.left - padding,
      width: rect.width + padding * 2,
      height: rect.height + padding * 2,
    });
  }, [step.targetSelector, isCentered]);

  useEffect(() => {
    // 步骤变化时，滚动目标元素到可视区域
    if (!isCentered) {
      const target = document.querySelector(step.targetSelector) as HTMLElement | null;
      if (target) {
        const rect = target.getBoundingClientRect();
        if (rect.top < 100 || rect.bottom > window.innerHeight - 100) {
          target.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      }
    }
  }, [step.id, step.targetSelector, isCentered]);

  useEffect(() => {
    // 延迟一帧执行，确保DOM已渲染
    const rafId = requestAnimationFrame(() => {
      updateSpotlight();
    });

    window.addEventListener('resize', updateSpotlight);
    window.addEventListener('scroll', updateSpotlight, true);

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('resize', updateSpotlight);
      window.removeEventListener('scroll', updateSpotlight, true);
    };
  }, [updateSpotlight]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onSkip();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onSkip]);

  // 居中模式（欢迎步骤）：全屏遮罩，不阻止点击（因为WelcomeModal在最上层）
  if (isCentered || !spotlight) {
    return (
      <div
        className="fixed inset-0 z-[9999] bg-black/60"
        style={{ pointerEvents: 'none' }}
        aria-hidden="true"
      />
    );
  }

  const { top, left, width, height } = spotlight;
  const vw = window.innerWidth;
  const vh = window.innerHeight;

  return (
    <div className="fixed inset-0 z-[9999]" aria-hidden="true">
      {/* 四块遮罩实现聚光灯效果，所有遮罩都阻止点击 */}
      {/* 上方 */}
      <div
        className="fixed bg-black/60 transition-all duration-300 ease-out"
        style={{ top: 0, left: 0, width: '100%', height: `${top}px` }}
      />
      {/* 下方 */}
      <div
        className="fixed bg-black/60 transition-all duration-300 ease-out"
        style={{ top: `${top + height}px`, left: 0, width: '100%', height: `${vh - top - height}px` }}
      />
      {/* 左侧 */}
      <div
        className="fixed bg-black/60 transition-all duration-300 ease-out"
        style={{ top: `${top}px`, left: 0, width: `${left}px`, height: `${height}px` }}
      />
      {/* 右侧 */}
      <div
        className="fixed bg-black/60 transition-all duration-300 ease-out"
        style={{ top: `${top}px`, left: `${left + width}px`, width: `${vw - left - width}px`, height: `${height}px` }}
      />

      {/* 聚光灯边框 */}
      <div
        className="fixed rounded-lg transition-all duration-300 ease-out pointer-events-none"
        style={{
          top: `${top}px`,
          left: `${left}px`,
          width: `${width}px`,
          height: `${height}px`,
          border: '2px solid rgba(59, 130, 246, 0.9)',
          boxShadow: '0 0 20px rgba(59, 130, 246, 0.3)',
        }}
      />
    </div>
  );
}

export default OnboardingOverlay;
