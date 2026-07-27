import { useEffect, useState, useLayoutEffect, useRef, useCallback } from 'react';
import { ChevronLeft, ChevronRight, Check, X } from 'lucide-react';
import type { TourStep } from './tourSteps';

interface OnboardingTooltipProps {
  step: TourStep;
  currentStepIndex: number;
  totalSteps: number;
  onNext: () => void;
  onPrev: () => void;
  onSkip: () => void;
  onComplete: () => void;
}

interface TooltipPosition {
  top: number;
  left: number;
  placement: 'top' | 'bottom' | 'left' | 'right';
}

const TOOLTIP_WIDTH = 340;
const TOOLTIP_GAP = 16;
const VIEWPORT_PADDING = 16;

function OnboardingTooltip({
  step,
  currentStepIndex,
  totalSteps,
  onNext,
  onPrev,
  onSkip,
  onComplete,
}: OnboardingTooltipProps) {
  const tooltipRef = useRef<HTMLDivElement>(null);
  const [position, setPosition] = useState<TooltipPosition | null>(null);

  const isFirstStep = currentStepIndex === 0;
  const isLastStep = currentStepIndex === totalSteps - 1;
  const isWelcome = step.targetSelector === 'body';

  const calculatePosition = useCallback((): TooltipPosition | null => {
    if (isWelcome) {
      return {
        top: window.innerHeight / 2 - 180,
        left: window.innerWidth / 2 - TOOLTIP_WIDTH / 2,
        placement: 'top',
      };
    }

    const target = document.querySelector(step.targetSelector) as HTMLElement | null;
    if (!target) return null;

    const rect = target.getBoundingClientRect();
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;

    // 估算tooltip高度（大约200px）
    const estimatedHeight = 200;
    let placement = step.position;
    let top = 0;
    let left = 0;

    // 计算位置并自动调整
    const calcForPlacement = (p: 'top' | 'bottom' | 'left' | 'right') => {
      let t = 0;
      let l = 0;
      switch (p) {
        case 'top':
          t = rect.top - estimatedHeight - TOOLTIP_GAP;
          l = rect.left + rect.width / 2 - TOOLTIP_WIDTH / 2;
          break;
        case 'bottom':
          t = rect.bottom + TOOLTIP_GAP;
          l = rect.left + rect.width / 2 - TOOLTIP_WIDTH / 2;
          break;
        case 'left':
          t = rect.top + rect.height / 2 - estimatedHeight / 2;
          l = rect.left - TOOLTIP_WIDTH - TOOLTIP_GAP;
          break;
        case 'right':
          t = rect.top + rect.height / 2 - estimatedHeight / 2;
          l = rect.right + TOOLTIP_GAP;
          break;
      }
      return { top: t, left: l };
    };

    // 先尝试指定位置
    let pos = calcForPlacement(placement);

    // 检查是否超出视口，自动调整
    const isOutOfBounds = (p: { top: number; left: number }) => {
      return (
        p.top < VIEWPORT_PADDING ||
        p.top + estimatedHeight > viewportHeight - VIEWPORT_PADDING ||
        p.left < VIEWPORT_PADDING ||
        p.left + TOOLTIP_WIDTH > viewportWidth - VIEWPORT_PADDING
      );
    };

    if (isOutOfBounds(pos)) {
      // 尝试其他位置
      const alternatives: Array<'top' | 'bottom' | 'left' | 'right'> = ['bottom', 'top', 'right', 'left'];
      for (const alt of alternatives) {
        if (alt === placement) continue;
        const altPos = calcForPlacement(alt);
        if (!isOutOfBounds(altPos)) {
          placement = alt;
          pos = altPos;
          break;
        }
      }
    }

    // 最终钳制到视口范围内
    top = Math.max(
      VIEWPORT_PADDING,
      Math.min(pos.top, viewportHeight - estimatedHeight - VIEWPORT_PADDING)
    );
    left = Math.max(
      VIEWPORT_PADDING,
      Math.min(pos.left, viewportWidth - TOOLTIP_WIDTH - VIEWPORT_PADDING)
    );

    return { top, left, placement };
  }, [step.targetSelector, step.position, isWelcome]);

  useLayoutEffect(() => {
    setPosition(calculatePosition());
  }, [calculatePosition]);

  useEffect(() => {
    const handleUpdate = () => setPosition(calculatePosition());
    window.addEventListener('resize', handleUpdate);
    window.addEventListener('scroll', handleUpdate, true);
    return () => {
      window.removeEventListener('resize', handleUpdate);
      window.removeEventListener('scroll', handleUpdate, true);
    };
  }, [calculatePosition]);

  if (!position) return null;

  // 箭头位置样式
  const getArrowStyle = (): React.CSSProperties => {
    if (isWelcome) return { display: 'none' };

    const target = document.querySelector(step.targetSelector) as HTMLElement | null;
    if (!target) return { display: 'none' };

    const rect = target.getBoundingClientRect();
    const arrowSize = 10;

    switch (position.placement) {
      case 'top':
        return {
          bottom: -arrowSize,
          left: `${rect.left + rect.width / 2 - position.left - arrowSize}px`,
          borderLeft: `${arrowSize}px solid transparent`,
          borderRight: `${arrowSize}px solid transparent`,
          borderTop: `${arrowSize}px solid white`,
        };
      case 'bottom':
        return {
          top: -arrowSize,
          left: `${rect.left + rect.width / 2 - position.left - arrowSize}px`,
          borderLeft: `${arrowSize}px solid transparent`,
          borderRight: `${arrowSize}px solid transparent`,
          borderBottom: `${arrowSize}px solid white`,
        };
      case 'left':
        return {
          right: -arrowSize,
          top: `${rect.top + rect.height / 2 - position.top - arrowSize}px`,
          borderTop: `${arrowSize}px solid transparent`,
          borderBottom: `${arrowSize}px solid transparent`,
          borderLeft: `${arrowSize}px solid white`,
        };
      case 'right':
        return {
          left: -arrowSize,
          top: `${rect.top + rect.height / 2 - position.top - arrowSize}px`,
          borderTop: `${arrowSize}px solid transparent`,
          borderBottom: `${arrowSize}px solid transparent`,
          borderRight: `${arrowSize}px solid white`,
        };
      default:
        return { display: 'none' };
    }
  };

  return (
    <div
      ref={tooltipRef}
      className="fixed z-[10000] bg-white rounded-xl shadow-2xl"
      style={{
        top: `${position.top}px`,
        left: `${position.left}px`,
        width: `${TOOLTIP_WIDTH}px`,
      }}
    >
      {/* 箭头 */}
      <div
        className="absolute w-0 h-0"
        style={getArrowStyle()}
      />

      <div className="p-5">
        {/* 头部：步骤指示 + 关闭 */}
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-medium text-primary-600 bg-primary-50 px-2.5 py-1 rounded-full">
            {currentStepIndex + 1} / {totalSteps}
          </span>
          <button
            onClick={onSkip}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors min-w-8 min-h-8 flex items-center justify-center"
            aria-label="跳过引导"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* 标题 */}
        <h3 className="text-lg font-bold text-slate-900 mb-2">{step.title}</h3>

        {/* 描述 */}
        <p className="text-sm text-slate-500 leading-relaxed mb-5">{step.description}</p>

        {/* 进度指示点 */}
        <div className="flex items-center justify-center gap-1.5 mb-4">
          {Array.from({ length: totalSteps }).map((_, i) => (
            <div
              key={i}
              className={`w-2 h-2 rounded-full transition-all duration-200 ${
                i === currentStepIndex
                  ? 'w-6 bg-primary-500'
                  : i < currentStepIndex
                  ? 'bg-primary-300'
                  : 'bg-slate-200'
              }`}
            />
          ))}
        </div>

        {/* 按钮 */}
        <div className="flex items-center justify-between">
          <div>
            {!isFirstStep && (
              <button
                onClick={onPrev}
                className="flex items-center gap-1 px-3 py-2 text-sm text-slate-600 hover:text-slate-900 hover:bg-slate-100 rounded-lg transition-colors"
              >
                <ChevronLeft className="w-4 h-4" />
                上一步
              </button>
            )}
          </div>
          <div className="flex items-center gap-2">
            {!isLastStep ? (
              <button
                onClick={onNext}
                className="flex items-center gap-1 px-4 py-2 text-sm font-medium text-white bg-primary-500 hover:bg-primary-600 rounded-lg transition-colors"
              >
                下一步
                <ChevronRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={onComplete}
                className="flex items-center gap-1 px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-primary-500 to-accent-500 hover:shadow-lg hover:shadow-primary-500/25 rounded-lg transition-all"
              >
                <Check className="w-4 h-4" />
                完成
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default OnboardingTooltip;
