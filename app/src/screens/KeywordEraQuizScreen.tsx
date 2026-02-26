import React, { useEffect } from "react";
import {
  StyleSheet,
  View,
  FlatList,
  Animated,
  KeyboardAvoidingView,
  Platform,
} from "react-native";

import { ActivityIndicator, Surface, useTheme } from "react-native-paper";
import AppText from "../components/common/AppText";
import { NativeStackScreenProps } from "@react-navigation/native-stack";
import { useNewWordEraQuiz } from "../context/NewWordEraQuizContext";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { quizScreenStyles, eraQuizStyles } from "../theme/quizStyles";
import KeywordEraQuizCard from "../components/KeywordEraQuizCard";
import { QuizButton, QuizNavigation } from "../components/QuizLayout";
import QuizScreenLayout from "../components/common/QuizScreenLayout";
import { useQuizScreenLogic } from "../hooks/useQuizScreenLogic";
import texts from "../../assets/texts.json";

type Props = NativeStackScreenProps<RootStackParamList, "KeywordEraQuizScreen">;

const KeywordEraQuizScreen: React.FC<Props> = () => {
  const theme = useTheme();
  const {
    problems,
    currentIndex,
    totalProblems,
    goToNext,
    goToPrevious,
    setCurrentIndex,
    loading,
    cardStates,
    updateCardState,
    resetAllCards,
  } = useNewWordEraQuiz();

  useEffect(() => {
    resetAllCards();
  }, []);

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
    itemsLength: problems.length,
    setCurrentIndex,
    updateCardState,
    goToNext,
    goToPrevious,
  });

  const currentCardState = cardStates[currentIndex] || { isFlipped: false };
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
        <ActivityIndicator animating />
      </Surface>
    );
  }

  if (!problems || problems.length === 0) {
    return (
      <Surface style={quizScreenStyles.center}>
        <AppText>{texts.componentContents.noQuestion}</AppText>
      </Surface>
    );
  }

  return (
    <QuizScreenLayout
      data={problems}
      renderItem={({ item, index }) => (
        <KeywordEraQuizCard
          problem={item}
          index={index}
          totalProblems={totalProblems}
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
          updateCardState(currentIndex, { isFlipped: false });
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

export default KeywordEraQuizScreen;
