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
import { useQuiz } from "../context/QuizContext";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { quizScreenStyles } from "../theme/quizStyles";
import QuizCard from "../components/QuizCard";
import { QuizButton, QuizNavigation } from "../components/QuizLayout";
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
    itemsLength: quizProblems.length,
    setCurrentIndex,
    updateCardState,
    goToNext,
    goToPrevious,
  });

  const currentCardState = cardStates[currentIndex] || { answer: "", isFlipped: false };
  const { isFlipped } = currentCardState;

  const handleFlip = () => {
    updateCardState(currentIndex, { isFlipped: !isFlipped });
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

  const content = (
    <>
      <QuizNavigation
        currentIndex={currentIndex}
        totalProblems={totalProblems}
        onPrevious={handlePrev}
        onNext={handleNext}
      />

      <View style={[quizScreenStyles.scrollContent, { padding: 0 }]}>
        <FlatList
          ref={flatListRef}
          data={quizProblems}
          renderItem={({ item, index }) => (
            <QuizCard problem={item} index={index} />
          )}
          keyExtractor={(item) => item.id.toString()}
          horizontal
          pagingEnabled
          showsHorizontalScrollIndicator={false}
          onViewableItemsChanged={onViewableItemsChanged.current}
          viewabilityConfig={viewabilityConfig.current}
          getItemLayout={(_, index) => ({
            length: width,
            offset: width * index,
            index,
          })}
          initialScrollIndex={currentIndex}
          initialNumToRender={1}
          maxToRenderPerBatch={2}
          windowSize={3}
          removeClippedSubviews={true}
          keyboardDismissMode="on-drag"
        />
      </View>

      <View style={styles.fixedButtonContainer}>
        <QuizButton isFlipped={isFlipped} onPress={handleFlip} />
      </View>
    </>
  );

  return (
    <Surface style={quizScreenStyles.container}>
      {Platform.OS === "android" ? (
        <Animated.View
          style={{ flex: 1, transform: [{ translateY: keyboardShift }] }}
        >
          {content}
        </Animated.View>
      ) : (
        <KeyboardAvoidingView
          behavior="position"
          enabled={SHOULD_AVOID_KEYBOARD}
          style={{ flex: 1 }}
          contentContainerStyle={{ flex: 1 }}
          keyboardVerticalOffset={Platform.OS === "ios" ? -50 : 0}
        >
          {content}
        </KeyboardAvoidingView>
      )}
    </Surface>
  );
};

const styles = StyleSheet.create({
  fixedButtonContainer: {
    padding: spacing.md,
    marginTop: spacing.lg,
    alignItems: "center",
  },
});

export default QuizScreen;
