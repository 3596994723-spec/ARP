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
  const [hasInteracted, setHasInteracted] = useState(false);

  const getStorageKey = () => {
    if (user?.id) {
      return `${ONBOARDING_STORAGE_KEY}_${user.id}`;
    }
    return ONBOARDING_STORAGE_KEY;
  };

  useEffect(() => {
    if (!isAuthenticated || !user) return;
    if (hasInteracted) return;
    if (isActive) return;
    if (showWelcome) return;

    const storageKey = getStorageKey();
    const hasShown = localStorage.getItem(storageKey) === 'true';
    if (hasShown) return;

    if (!user.onboarding_completed) {
      const timer = setTimeout(() => {
        setShowWelcome(true);
      }, 800);
      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, user, hasInteracted, isActive, showWelcome]);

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
    const storageKey = getStorageKey();
    localStorage.setItem(storageKey, 'true');
    apiCompleteOnboarding();
  }, [apiCompleteOnboarding, user?.id]);

  const skipFromWelcome = useCallback(() => {
    setHasInteracted(true);
    setShowWelcome(false);
    setIsActive(false);
    setCurrentStep(0);
    const storageKey = getStorageKey();
    localStorage.setItem(storageKey, 'true');
    apiCompleteOnboarding();
  }, [apiCompleteOnboarding, user?.id]);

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
    const storageKey = getStorageKey();
    localStorage.setItem(storageKey, 'true');
    apiCompleteOnboarding();
  }, [apiCompleteOnboarding, user?.id]);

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

      {showWelcome && (
        <WelcomeModal onStart={startTour} onSkip={skipFromWelcome} />
      )}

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
