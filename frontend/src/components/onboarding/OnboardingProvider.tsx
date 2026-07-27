import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react';
import { useAuthStore } from '@/stores/useAuthStore';
import { tourSteps } from './tourSteps';
import WelcomeModal from './WelcomeModal';
import OnboardingOverlay from './OnboardingOverlay';
import OnboardingTooltip from './OnboardingTooltip';

const ONBOARDING_STORAGE_KEY = 'onboarding_shown';

interface OnboardingContextType {
  isActive: boolean;
  currentStep: number;
  startTour: () => void;
  nextStep: () => void;
  prevStep: () => void;
  skipTour: () => void;
  completeTour: () => void;
}

const OnboardingContext = createContext<OnboardingContextType | null>(null);

export function useOnboarding() {
  const context = useContext(OnboardingContext);
  if (!context) {
    throw new Error('useOnboarding must be used within an OnboardingProvider');
  }
  return context;
}

interface OnboardingProviderProps {
  children: ReactNode;
}

function OnboardingProvider({ children }: OnboardingProviderProps) {
  const { user, isAuthenticated, completeOnboarding: apiCompleteOnboarding, updateOnboardingStep: apiUpdateStep } = useAuthStore();
  const [showWelcome, setShowWelcome] = useState(false);
  const [isActive, setIsActive] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  // 标记用户是否已经与引导交互过（点击了开始/跳过/完成）
  // 用于防止user引用变化导致useEffect重复触发弹窗
  const [hasInteracted, setHasInteracted] = useState(false);

  // 检查是否需要显示引导
  useEffect(() => {
    if (!isAuthenticated || !user) return;
    if (hasInteracted) return;  // 已交互过就不再自动弹出
    if (isActive) return;       // tour进行中不弹出

    // 检查localStorage
    const hasShown = localStorage.getItem(ONBOARDING_STORAGE_KEY) === 'true';
    if (hasShown) return;

    // 如果用户未完成引导
    if (!user.onboarding_completed) {
      const timer = setTimeout(() => {
        setShowWelcome(true);
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, user, hasInteracted, isActive]);

  const startTour = useCallback(() => {
    setHasInteracted(true);
    setShowWelcome(false);
    setIsActive(true);
    setCurrentStep(0);
    apiUpdateStep(0);
  }, [apiUpdateStep]);

  const skipTour = useCallback(() => {
    setHasInteracted(true);
    setShowWelcome(false);
    setIsActive(false);
    setCurrentStep(0);
    // 标记为已完成，不再弹出
    localStorage.setItem(ONBOARDING_STORAGE_KEY, 'true');
    apiCompleteOnboarding();
  }, [apiCompleteOnboarding]);

  const skipFromWelcome = useCallback(() => {
    setHasInteracted(true);
    setShowWelcome(false);
    setIsActive(false);
    setCurrentStep(0);
    localStorage.setItem(ONBOARDING_STORAGE_KEY, 'true');
    apiCompleteOnboarding();
  }, [apiCompleteOnboarding]);

  const nextStep = useCallback(() => {
    if (currentStep < tourSteps.length - 1) {
      const next = currentStep + 1;
      setCurrentStep(next);
      apiUpdateStep(next);
    }
  }, [currentStep, apiUpdateStep]);

  const prevStep = useCallback(() => {
    if (currentStep > 0) {
      const prev = currentStep - 1;
      setCurrentStep(prev);
      apiUpdateStep(prev);
    }
  }, [currentStep, apiUpdateStep]);

  const completeTour = useCallback(() => {
    setHasInteracted(true);
    setIsActive(false);
    setCurrentStep(0);
    localStorage.setItem(ONBOARDING_STORAGE_KEY, 'true');
    apiCompleteOnboarding();
  }, [apiCompleteOnboarding]);

  const contextValue: OnboardingContextType = {
    isActive,
    currentStep,
    startTour,
    nextStep,
    prevStep,
    skipTour,
    completeTour,
  };

  return (
    <OnboardingContext.Provider value={contextValue}>
      {children}

      {/* 欢迎弹窗 */}
      {showWelcome && (
        <WelcomeModal onStart={startTour} onSkip={skipFromWelcome} />
      )}

      {/* 引导遮罩和提示 */}
      {isActive && (
        <>
          <OnboardingOverlay step={tourSteps[currentStep]} onSkip={skipTour} />
          <OnboardingTooltip
            step={tourSteps[currentStep]}
            currentStepIndex={currentStep}
            totalSteps={tourSteps.length}
            onNext={nextStep}
            onPrev={prevStep}
            onSkip={skipTour}
            onComplete={completeTour}
          />
        </>
      )}
    </OnboardingContext.Provider>
  );
}

export default OnboardingProvider;
