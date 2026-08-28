import { useState, useRef, useCallback, useEffect } from 'react';

export interface UseSwipeOptions {
  onSwipeLeft?: () => void;
  onSwipeRight?: () => void;
  onSwipeUp?: () => void;
  onSwipeDown?: () => void;
  threshold?: number;
  preventDefault?: boolean;
}

export function useSwipe<T extends HTMLElement = HTMLDivElement>(options: UseSwipeOptions = {}) {
  const {
    onSwipeLeft,
    onSwipeRight,
    onSwipeUp,
    onSwipeDown,
    threshold = 50,
    preventDefault = false,
  } = options;

  const ref = useRef<T>(null);
  const touchStartRef = useRef<{ x: number; y: number } | null>(null);
  const [isSwiping, setIsSwiping] = useState(false);

  const handleTouchStart = useCallback((e: React.TouchEvent<T>) => {
    const touch = e.touches[0];
    touchStartRef.current = { x: touch.clientX, y: touch.clientY };
    setIsSwiping(false);
  }, []);

  const handleTouchMove = useCallback((e: React.TouchEvent<T>) => {
    if (!touchStartRef.current) return;

    const touch = e.touches[0];
    const deltaX = touch.clientX - touchStartRef.current.x;
    const deltaY = touch.clientY - touchStartRef.current.y;

    if (Math.abs(deltaX) > 10 || Math.abs(deltaY) > 10) {
      setIsSwiping(true);
    }

    if (preventDefault) {
      e.preventDefault();
    }
  }, [preventDefault]);

  const handleTouchEnd = useCallback((e: React.TouchEvent<T>) => {
    if (!touchStartRef.current) return;

    const touch = e.changedTouches[0];
    const deltaX = touch.clientX - touchStartRef.current.x;
    const deltaY = touch.clientY - touchStartRef.current.y;

    const absX = Math.abs(deltaX);
    const absY = Math.abs(deltaY);

    if (Math.max(absX, absY) >= threshold) {
      if (absX > absY) {
        if (deltaX > 0) {
          onSwipeRight?.();
        } else {
          onSwipeLeft?.();
        }
      } else {
        if (deltaY > 0) {
          onSwipeDown?.();
        } else {
          onSwipeUp?.();
        }
      }
    }

    touchStartRef.current = null;
    setIsSwiping(false);
  }, [threshold, onSwipeLeft, onSwipeRight, onSwipeUp, onSwipeDown]);

  const handlers = {
    onTouchStart: handleTouchStart,
    onTouchMove: handleTouchMove,
    onTouchEnd: handleTouchEnd,
  };

  return { ref, isSwiping, handlers };
}

export interface UsePullToRefreshOptions {
  onRefresh: () => Promise<void> | void;
  threshold?: number;
  maxDistance?: number;
}

export function usePullToRefresh<T extends HTMLElement = HTMLDivElement>(options: UsePullToRefreshOptions) {
  const { onRefresh, threshold = 60, maxDistance = 100 } = options;

  const ref = useRef<T>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [pullDistance, setPullDistance] = useState(0);
  const touchStartRef = useRef<{ y: number; scrollTop: number } | null>(null);

  const handleTouchStart = useCallback((e: React.TouchEvent<T>) => {
    if (isRefreshing) return;
    const el = ref.current;
    if (!el) return;

    const touch = e.touches[0];
    touchStartRef.current = {
      y: touch.clientY,
      scrollTop: el.scrollTop,
    };
  }, [isRefreshing]);

  const handleTouchMove = useCallback((e: React.TouchEvent<T>) => {
    if (!touchStartRef.current || isRefreshing) return;

    const el = ref.current;
    if (!el) return;

    const touch = e.touches[0];
    const deltaY = touch.clientY - touchStartRef.current.y;

    if (deltaY > 0 && touchStartRef.current.scrollTop <= 0) {
      const distance = Math.min(deltaY * 0.5, maxDistance);
      setPullDistance(distance);
      if (distance >= threshold) {
        e.preventDefault();
      }
    }
  }, [isRefreshing, threshold, maxDistance]);

  const handleTouchEnd = useCallback(async () => {
    if (!touchStartRef.current || isRefreshing) return;

    if (pullDistance >= threshold) {
      setIsRefreshing(true);
      setPullDistance(threshold);
      try {
        await onRefresh();
      } finally {
        setIsRefreshing(false);
        setPullDistance(0);
      }
    } else {
      setPullDistance(0);
    }

    touchStartRef.current = null;
  }, [pullDistance, threshold, isRefreshing, onRefresh]);

  const handlers = {
    onTouchStart: handleTouchStart,
    onTouchMove: handleTouchMove,
    onTouchEnd: handleTouchEnd,
  };

  return {
    ref,
    isRefreshing,
    pullDistance,
    handlers,
    canRefresh: pullDistance >= threshold,
  };
}
