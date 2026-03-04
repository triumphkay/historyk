import React, { useEffect, useLayoutEffect, useState } from "react";
import { MaterialCommunityIcons } from "@expo/vector-icons";
import {
  Animated,
  StyleSheet,
  View,
} from "react-native";

import {
  ActivityIndicator,
  Button,
  IconButton,
  Modal,
  Portal,
  Surface,
  Switch,
  useTheme,
} from "react-native-paper";
import AppText from "../components/common/AppText";
import { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useQuiz } from "../context/QuizContext";
import { useSettings } from "../context/SettingsContext";
import { useQuizResult } from "../context/QuizResultContext";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { quizScreenStyles } from "../theme/quizStyles";
import QuizCard from "../components/QuizCard";
import { QuizButton, QuizNavigation } from "../components/QuizLayout";
import QuizScreenLayout from "../components/common/QuizScreenLayout";
import { useQuizScreenLogic } from "../hooks/useQuizScreenLogic";
import texts from "../../assets/texts.json";

type Props = NativeStackScreenProps<RootStackParamList, "Quiz">;

const QuizScreen: React.FC<Props> = ({ navigation }) => {
  const {
    quizProblems,
    currentIndex,
    totalProblems,
    goToPrevious,
    setCurrentIndex,
    loading,
    cardStates,
    updateCardState,
    resetAllCards,
    deferKnownEnabled,
    setDeferKnownEnabled,
    sortByImportanceEnabled,
    setSortByImportanceEnabled,
    goToNextWithDeferral,
    deferIndexToKnownTail,
    partitionKnownToTail,
  } = useQuiz();
  const theme = useTheme();
  const { quizInputMode } = useSettings();
  const { getResult } = useQuizResult();
  const [isDeferModalVisible, setIsDeferModalVisible] = useState(false);
  const opacity = useState(new Animated.Value(1))[0];
  const isAnimatingRef = React.useRef(false);
  const pendingSortCheckRef = React.useRef(false);

  useEffect(() => {
    resetAllCards();
  }, []);

  useEffect(() => {
    resetAllCards();
  }, [quizInputMode]);

  useEffect(() => {
    const unsubscribe = navigation.addListener("focus", () => {
      setCurrentIndex(0);
      resetAllCards();
    });
    return unsubscribe;
  }, [navigation, setCurrentIndex, resetAllCards]);

  useLayoutEffect(() => {
    navigation.setOptions({
      headerRight: () => (
        <IconButton
          icon="tune-variant"
          size={20}
          onPress={() => setIsDeferModalVisible(true)}
        />
      ),
    });
  }, [navigation]);

  const goToNextWithCurrentDeferral = () => {
    const current = quizProblems[currentIndex];
    const isKnown = current ? getResult(current.id).correct > 0 : false;
    const knownIds = quizProblems
      .filter((item) => getResult(item.id).correct > 0)
      .map((item) => item.id);
    const firstKnownIndex = quizProblems.findIndex((item) =>
      knownIds.includes(item.id)
    );
    const inKnownSection =
      firstKnownIndex >= 0 && currentIndex >= firstKnownIndex;
    const hasUnknown = quizProblems.some(
      (item) => getResult(item.id).correct === 0
    );
    if (deferKnownEnabled && isKnown && hasUnknown && !inKnownSection) {
      runDissolve(() => deferIndexToKnownTail(currentIndex));
      return;
    }
    goToNextWithDeferral(false);
  };

  const {
    width,
    flatListRef,
    keyboardShift,
    SHOULD_AVOID_KEYBOARD,
    onViewableItemsChanged,
    viewabilityConfig,
    handleNext,
    handlePrev,
    jumpToIndex,
  } = useQuizScreenLogic({
    currentIndex,
    itemsLength: quizProblems.length,
    setCurrentIndex,
    updateCardState,
    goToNext: goToNextWithCurrentDeferral,
    goToPrevious,
  });

  const currentCardState = cardStates[currentIndex] || { answer: "", isFlipped: false };
  const { isFlipped } = currentCardState;

  const handleFlip = () => {
    if (isFlipped) {
      handleNext();
    } else {
      updateCardState(currentIndex, { isFlipped: true });
    }
  };

  const runDissolve = (action: () => void) => {
    if (isAnimatingRef.current) return;
    isAnimatingRef.current = true;
    Animated.timing(opacity, {
      toValue: 0,
      duration: 90,
      useNativeDriver: true,
    }).start(() => {
      action();
      Animated.timing(opacity, {
        toValue: 1,
        duration: 120,
        useNativeDriver: true,
      }).start(() => {
        isAnimatingRef.current = false;
      });
    });
  };

  const handleDeferToggle = (enabled: boolean) => {
    jumpToIndex(0);
    setDeferKnownEnabled(enabled);
    if (enabled) {
      const knownIds = quizProblems
        .filter((item) => getResult(item.id).correct > 0)
        .map((item) => item.id);
      runDissolve(() => {
        partitionKnownToTail(knownIds);
        jumpToIndex(0);
      });
      return;
    }
    runDissolve(() => jumpToIndex(0));
  };

  const handleSortToggle = (enabled: boolean) => {
    jumpToIndex(0);
    pendingSortCheckRef.current = true;
    setSortByImportanceEnabled(enabled);
  };

  useEffect(() => {
    if (!pendingSortCheckRef.current) return;
    pendingSortCheckRef.current = false;
    if (!quizProblems.length || isFlipped) return;
    if (deferKnownEnabled) {
      const knownIds = quizProblems
        .filter((item) => getResult(item.id).correct > 0)
        .map((item) => item.id);
      runDissolve(() => {
        partitionKnownToTail(knownIds);
        jumpToIndex(0);
      });
      return;
    }
    runDissolve(() => jumpToIndex(0));
  }, [quizProblems, currentIndex, deferKnownEnabled, isFlipped, getResult]);

  const jumpToKnownSection = () => {
    const knownIds = quizProblems
      .filter((item) => getResult(item.id).correct > 0)
      .map((item) => item.id);
    if (knownIds.length === 0) return;
    const firstKnownIndex = quizProblems.findIndex((item) =>
      knownIds.includes(item.id)
    );
    if (firstKnownIndex < 0) return;
    runDissolve(() => jumpToIndex(firstKnownIndex));
  };

  const canViewKnown =
    deferKnownEnabled &&
    quizProblems.some((item) => getResult(item.id).correct > 0);

  if (loading) {
    return (
      <Surface style={quizScreenStyles.center}>
        <ActivityIndicator animating color={theme.colors.primary} />
      </Surface>
    );
  }

  if (!quizProblems || quizProblems.length === 0) {
    return (
      <Surface style={quizScreenStyles.center}>
        <AppText>{texts.componentContents.noQuestion}</AppText>
      </Surface>
    );
  }

  return (
    <>
      <Portal>
        <Modal
          visible={isDeferModalVisible}
          onDismiss={() => setIsDeferModalVisible(false)}
          contentContainerStyle={[
            styles.modalContainer,
            { backgroundColor: theme.colors.surface },
          ]}
        >
          <View style={styles.modalRow}>
            <View style={styles.labelWithIcon}>
              <MaterialCommunityIcons
                name="sort-descending"
                size={18}
                color={theme.colors.onSurface}
              />
              <AppText style={[styles.modalLabel, { color: theme.colors.onSurface }]}>
                난이도 순으로 보기
              </AppText>
            </View>
            <Switch
              value={sortByImportanceEnabled}
              onValueChange={handleSortToggle}
            />
          </View>
          <View style={[styles.divider, { backgroundColor: theme.colors.outlineVariant }]} />
          <View style={styles.modalRow}>
            <View style={styles.labelWithIcon}>
              <MaterialCommunityIcons
                name="eye-off-outline"
                size={18}
                color={theme.colors.onSurface}
              />
              <AppText style={[styles.modalLabel, { color: theme.colors.onSurface }]}>
                아는 키워드 제외
              </AppText>
            </View>
            <Switch
              value={deferKnownEnabled}
              onValueChange={handleDeferToggle}
            />
          </View>
          <View style={[styles.divider, { backgroundColor: theme.colors.outlineVariant }]} />
          <View style={styles.modalRow}>
            <View
              style={[
                styles.labelWithIcon,
                !canViewKnown ? styles.disabledLabel : null,
              ]}
            >
              <MaterialCommunityIcons
                name="view-carousel-outline"
                size={18}
                color={theme.colors.onSurface}
              />
              <AppText style={[styles.modalLabel, { color: theme.colors.onSurface }]}>
                아는 키워드 보기
              </AppText>
            </View>
            <Button
              mode="outlined"
              onPress={jumpToKnownSection}
              compact
              style={styles.viewButton}
              contentStyle={styles.viewButtonContent}
              disabled={!canViewKnown}
            >
              보기
            </Button>
          </View>
          <Button
            mode="contained"
            onPress={() => setIsDeferModalVisible(false)}
            style={styles.closeButton}
          >
            닫기
          </Button>
        </Modal>
      </Portal>
      <Animated.View style={{ flex: 1, opacity }}>
        <QuizScreenLayout
          data={quizProblems}
          renderItem={({ item, index }) => (
            <QuizCard
              problem={item}
              index={index}
              onNext={handleNext}
              onPrev={handlePrev}
            />
          )}
          currentIndex={currentIndex}
          totalProblems={totalProblems}
          isFlipped={isFlipped}
          onFlip={handleFlip}
          onMomentumScrollEnd={(event) => {
            const index = Math.round(event.nativeEvent.contentOffset.x / width);
            if (index !== currentIndex) {
              setCurrentIndex(index);
              updateCardState(currentIndex, { isFlipped: false, answer: "" });
              if (deferKnownEnabled) {
                const current = quizProblems[index];
                const isKnown = current ? getResult(current.id).correct > 0 : false;
                const hasUnknown = quizProblems.some((item) => getResult(item.id).correct === 0);
                if (isKnown && hasUnknown) {
                  runDissolve(() => deferIndexToKnownTail(index));
                }
              }
            }
          }}
          width={width}
          flatListRef={flatListRef}
          keyboardShift={keyboardShift}
          SHOULD_AVOID_KEYBOARD={SHOULD_AVOID_KEYBOARD}
          onViewableItemsChanged={onViewableItemsChanged}
          viewabilityConfig={viewabilityConfig}
        />
      </Animated.View>
    </>
  );
};

const styles = StyleSheet.create({
  modalContainer: {
    marginHorizontal: spacing.lg,
    borderRadius: spacing.md,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.xl,
    minHeight: 210,
  },
  modalRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: spacing.md,
  },
  modalLabel: {
    fontWeight: "700",
  },
  labelWithIcon: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.xs,
  },
  divider: {
    height: 1,
    width: "100%",
    marginBottom: spacing.md,
  },
  closeButton: {
    marginTop: spacing.xl,
  },
  viewButton: {
    borderRadius: 4,
  },
  viewButtonContent: {
    height: 28,
    paddingHorizontal: spacing.xs,
    paddingVertical: 0,
  },
  disabledLabel: {
    opacity: 0.4,
  },
});

export default QuizScreen;
