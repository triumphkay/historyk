import React, { useEffect } from "react";
import {
  StyleSheet,
  View,
  FlatList,
  Animated,
  KeyboardAvoidingView,
  Platform,
} from "react-native";

import {
  ActivityIndicator,
  IconButton,
  Surface,
  useTheme,
} from "react-native-paper";
import AppText from "../components/common/AppText";
import { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useQuiz } from "../context/QuizContext";
import { useSettings } from "../context/SettingsContext";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { quizScreenStyles } from "../theme/quizStyles";
import QuizCard from "../components/QuizCard";
import { QuizButton, QuizNavigation } from "../components/QuizLayout";
import QuizScreenLayout from "../components/common/QuizScreenLayout";
import { useQuizScreenLogic } from "../hooks/useQuizScreenLogic";
import texts from "../../assets/texts.json";

type Props = NativeStackScreenProps<RootStackParamList, "Quiz">;

const QuizScreen: React.FC<Props> = () => {
  const {
    quizProblems,
    currentIndex,
    totalProblems,
    goToNext,
    goToPrevious,
    setCurrentIndex,
    loading,
    cardStates,
    updateCardState,
    resetAllCards,
  } = useQuiz();
  const theme = useTheme();
  const { quizInputMode } = useSettings();

  useEffect(() => {
    resetAllCards();
  }, []);

  useEffect(() => {
    resetAllCards();
  }, [quizInputMode]);

  const {
    width,
    flatListRef,
    keyboardShift,
    SHOULD_AVOID_KEYBOARD,
    onViewableItemsChanged,
    viewabilityConfig,
    handleNext,
    handlePrev,
  } = useQuizScreenLogic({
    currentIndex,
    itemsLength: quizProblems.length,
    setCurrentIndex,
    updateCardState,
    goToNext,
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
        }
      }}
      width={width}
      flatListRef={flatListRef}
      keyboardShift={keyboardShift}
      SHOULD_AVOID_KEYBOARD={SHOULD_AVOID_KEYBOARD}
      onViewableItemsChanged={onViewableItemsChanged}
      viewabilityConfig={viewabilityConfig}
    />
  );
};

const styles = StyleSheet.create({});

export default QuizScreen;
