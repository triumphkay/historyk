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
    updateCardState(currentIndex, { isFlipped: !isFlipped });
  };

  if (loading) {
    return (
      <Surface style={styles.center}>
        <ActivityIndicator animating />
      </Surface>
    );
  }

  if (!problems || problems.length === 0) {
    return (
      <Surface style={styles.center}>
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

      <View style={[styles.scrollContent, { padding: 0 }]}>
        <FlatList
          ref={flatListRef}
          data={problems}
          renderItem={({ item, index }) => (
            <KeywordEraQuizCard problem={item} index={index} />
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
    <Surface style={styles.container}>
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
  ...quizScreenStyles,
  ...eraQuizStyles,
  fixedButtonContainer: {
    padding: spacing.md,
    marginTop: spacing.lg,
    alignItems: "center",
  },
});

export default KeywordEraQuizScreen;
