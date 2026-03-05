import { useRef, useEffect } from 'react';
import { FlatList, Keyboard, Animated, Platform, useWindowDimensions } from 'react-native';

const KEYBOARD_SHIFT_DURATION = 250;
const KEYBOARD_SHIFT_AMOUNT = -150;
const SCREEN_HEIGHT_THRESHOLD = 900;

interface UseQuizScreenLogicProps {
  currentIndex: number;
  itemsLength: number;
  setCurrentIndex: (index: number) => void;
}

export const useQuizScreenLogic = ({
  currentIndex,
  itemsLength,
  setCurrentIndex,
}: UseQuizScreenLogicProps) => {
  const { width, height } = useWindowDimensions();
  const SHOULD_AVOID_KEYBOARD = height < SCREEN_HEIGHT_THRESHOLD;

  const keyboardShift = useRef(new Animated.Value(0)).current;
  const currentIndexRef = useRef(currentIndex);
  const flatListRef = useRef<FlatList>(null);
  const isProgrammaticScroll = useRef(false);
  const programmaticResetTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    currentIndexRef.current = currentIndex;
  }, [currentIndex]);

  // Dismiss keyboard on card change
  useEffect(() => {
    Keyboard.dismiss();
  }, [currentIndex]);

  // Android keyboard shift animation
  useEffect(() => {
    if (Platform.OS !== 'android') return;

    const onShow = () => {
      Animated.timing(keyboardShift, {
        toValue: SHOULD_AVOID_KEYBOARD ? KEYBOARD_SHIFT_AMOUNT : 0,
        duration: KEYBOARD_SHIFT_DURATION,
        useNativeDriver: true,
      }).start();
    };

    const onHide = () => {
      Animated.timing(keyboardShift, {
        toValue: 0,
        duration: KEYBOARD_SHIFT_DURATION,
        useNativeDriver: true,
      }).start();
    };

    const showListener = Keyboard.addListener('keyboardDidShow', onShow);
    const hideListener = Keyboard.addListener('keyboardDidHide', onHide);

    return () => {
      showListener.remove();
      hideListener.remove();
    };
  }, [SHOULD_AVOID_KEYBOARD, keyboardShift]);

  // Sync FlatList scroll position when currentIndex changes programmatically
  useEffect(() => {
    if (flatListRef.current && itemsLength > 0 && isProgrammaticScroll.current) {
      flatListRef.current.scrollToIndex({ index: currentIndex, animated: true });
      if (programmaticResetTimer.current) {
        clearTimeout(programmaticResetTimer.current);
      }
      programmaticResetTimer.current = setTimeout(() => {
        isProgrammaticScroll.current = false;
      }, 350);
    }
  }, [currentIndex, itemsLength]);

  useEffect(() => {
    return () => {
      if (programmaticResetTimer.current) {
        clearTimeout(programmaticResetTimer.current);
      }
    };
  }, []);

  const onViewableItemsChanged = useRef(
    ({ viewableItems }: { viewableItems: Array<{ index: number | null }> }) => {
      if (isProgrammaticScroll.current) return;
      if (!viewableItems.length) return;

      const firstVisible = viewableItems[0];
      const currentIdx = currentIndexRef.current;

      if (firstVisible.index !== null && firstVisible.index !== currentIdx) {
        setCurrentIndex(firstVisible.index);
      }
    }
  );

  const viewabilityConfig = useRef({
    itemVisiblePercentThreshold: 40,
  });

  const jumpToIndex = (index: number) => {
    isProgrammaticScroll.current = true;
    if (programmaticResetTimer.current) {
      clearTimeout(programmaticResetTimer.current);
    }
    programmaticResetTimer.current = setTimeout(() => {
      isProgrammaticScroll.current = false;
    }, 350);
    setCurrentIndex(index);
  };

  // Release programmatic scroll lock when momentum scroll finishes
  const onMomentumScrollEnd = () => {
    if (isProgrammaticScroll.current) {
      if (programmaticResetTimer.current) {
        clearTimeout(programmaticResetTimer.current);
        programmaticResetTimer.current = null;
      }
      isProgrammaticScroll.current = false;
    }
  };

  return {
    width,
    flatListRef,
    keyboardShift,
    SHOULD_AVOID_KEYBOARD,
    onViewableItemsChanged,
    viewabilityConfig,
    onMomentumScrollEnd,
    jumpToIndex,
  };
};
