import React, { useEffect, useLayoutEffect, useMemo, useState } from "react";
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
import QuizScreenLayout from "../components/common/QuizScreenLayout";
import { useQuizScreenLogic } from "../hooks/useQuizScreenLogic";
import texts from "../../assets/texts.json";

type Props = NativeStackScreenProps<RootStackParamList, "Quiz">;

const QuizScreen: React.FC<Props> = ({ navigation }) => {
  const {
    quizProblems,
    totalProblems,
    setCurrentIndex,
    loading,
    cardStates,
    updateCardState,
    resetAllCards,
    deferKnownEnabled,
    setDeferKnownEnabled,
    sortByImportanceEnabled,
    setSortByImportanceEnabled,
  } = useQuiz();
  const theme = useTheme();
  const { quizInputMode } = useSettings();
  const { getResult } = useQuizResult();
  const [isDeferModalVisible, setIsDeferModalVisible] = useState(false);
  const [knownOnlyEnabled, setKnownOnlyEnabled] = useState(false);
  const opacity = useState(new Animated.Value(1))[0];
  const isAnimatingRef = React.useRef(false);

  // Snapshot: computed once at toggle time, not live.
  // Prevents cards from disappearing while user is answering.
  const [displayProblems, setDisplayProblems] = useState(quizProblems);

  // currentIndex is always relative to displayProblems.
  const [currentIndex, setLocalCurrentIndex] = useState(0);

  // O(1) id→sourceIndex map
  const sourceIndexById = useMemo(
    () => new Map(quizProblems.map((p, i) => [p.id, i])),
    [quizProblems]
  );

  const displayToSourceIndex = useMemo(
    () => displayProblems.map(item => sourceIndexById.get(item.id) ?? -1),
    [displayProblems, sourceIndexById]
  );
  const knownKeywordCount = useMemo(
    () => quizProblems.filter((item) => getResult(item.id).correct > 0).length,
    [quizProblems, getResult]
  );

  const {
    width,
    flatListRef,
    keyboardShift,
    SHOULD_AVOID_KEYBOARD,
    onViewableItemsChanged,
    viewabilityConfig,
    onMomentumScrollEnd,
    jumpToIndex,
  } = useQuizScreenLogic({
    currentIndex,
    itemsLength: displayProblems.length,
    setCurrentIndex: (idx) => {
      setLocalCurrentIndex(idx);
      setCurrentIndex(idx);
    },
  });

  const currentSourceIndex = React.useMemo(() => {
    const _src = displayToSourceIndex[currentIndex];
    return _src !== undefined && _src >= 0 ? _src : currentIndex;
  }, [displayToSourceIndex, currentIndex]);
  const currentCardState = cardStates[currentSourceIndex] || { answer: "", isFlipped: false };
  const { isFlipped } = currentCardState;

  useEffect(() => {
    resetAllCards();
  }, []);

  useEffect(() => {
    resetAllCards();
  }, [quizInputMode]);

  // When currentIndex changes due to drag, reset the previous card flip state.
  // Uses sourceIndex to correctly target the original cardStates array.
  const prevSourceIndexRef = React.useRef<number>(-1);
  useEffect(() => {
    const prevSrc = prevSourceIndexRef.current;
    if (prevSrc >= 0) {
      updateCardState(prevSrc, { isFlipped: false });
    }
    prevSourceIndexRef.current = currentSourceIndex;
  }, [currentIndex]);

  useEffect(() => {
    const unsubscribe = navigation.addListener("focus", () => {
      setLocalCurrentIndex(0);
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

  // Compute and freeze the display list at toggle time
  const applyFilter = (deferred: boolean, knownOnly: boolean) => {
    let filtered = quizProblems;
    if (deferred) {
      filtered = quizProblems.filter(item => getResult(item.id).correct === 0);
    } else if (knownOnly) {
      filtered = quizProblems.filter(item => getResult(item.id).correct > 0);
    }
    return filtered;
  };

  const handleDeferToggle = (enabled: boolean) => {
    const newKnownOnly = enabled ? false : knownOnlyEnabled;
    setDeferKnownEnabled(enabled);
    setKnownOnlyEnabled(newKnownOnly);
    runDissolve(() => {
      setDisplayProblems(applyFilter(enabled, newKnownOnly));
      setLocalCurrentIndex(0);
      setCurrentIndex(0);
      jumpToIndex(0);
    });
  };

  const handleKnownOnlyToggle = (enabled: boolean) => {
    const newDeferred = enabled ? false : deferKnownEnabled;
    setKnownOnlyEnabled(enabled);
    setDeferKnownEnabled(newDeferred);
    runDissolve(() => {
      setDisplayProblems(applyFilter(newDeferred, enabled));
      setLocalCurrentIndex(0);
      setCurrentIndex(0);
      jumpToIndex(0);
    });
  };

  const handleSortToggle = (enabled: boolean) => {
    setSortByImportanceEnabled(enabled);
    runDissolve(() => {
      setDisplayProblems(applyFilter(deferKnownEnabled, knownOnlyEnabled));
      setLocalCurrentIndex(0);
      setCurrentIndex(0);
      jumpToIndex(0);
    });
  };

  // Update snapshot when quizProblems (sort order) changes
  useEffect(() => {
    setDisplayProblems(applyFilter(deferKnownEnabled, knownOnlyEnabled));
  }, [quizProblems]);

  const handleFlip = () => {
    if (isFlipped) {
      handleNextPress();
    } else {
      updateCardState(currentSourceIndex, { isFlipped: true });
    }
  };

  const handleNextPress = (target?: number) => {
    const next = typeof target === "number" ? target : currentIndex + 1;
    if (next < 0 || next >= displayProblems.length) return;
    updateCardState(currentSourceIndex, { isFlipped: false });
    jumpToIndex(next);
  };

  const handlePrevPress = (target?: number) => {
    const prev = typeof target === "number" ? target : currentIndex - 1;
    if (prev < 0 || prev >= displayProblems.length) return;
    updateCardState(currentSourceIndex, { isFlipped: false });
    jumpToIndex(prev);
  };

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
                knownKeywordCount === 0 ? styles.disabledLabel : null,
              ]}
            >
              <MaterialCommunityIcons
                name="eye-outline"
                size={18}
                color={theme.colors.onSurface}
              />
              <AppText style={[styles.modalLabel, { color: theme.colors.onSurface }]}>
                아는 키워드만 보기{" "}
                <AppText style={[styles.modalCount, { color: theme.colors.onSurfaceVariant }]}>
                  ({knownKeywordCount})
                </AppText>
              </AppText>
            </View>
            <Switch
              value={knownOnlyEnabled}
              onValueChange={handleKnownOnlyToggle}
              disabled={knownKeywordCount === 0}
            />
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
          data={displayProblems}
          renderItem={({ item, index }) => (
            <QuizCard
              problem={item}
              index={index}
              sourceIndex={displayToSourceIndex[index] ?? index}
              displayTotal={displayProblems.length}
              onNext={handleNextPress}
              onPrev={handlePrevPress}
            />
          )}
          currentIndex={currentIndex}
          totalProblems={totalProblems}
          isFlipped={isFlipped}
          onFlip={handleFlip}
          onMomentumScrollEnd={onMomentumScrollEnd}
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
  modalCount: {
    fontWeight: "400",
  },
  disabledLabel: {
    opacity: 0.45,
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
});

export default QuizScreen;
