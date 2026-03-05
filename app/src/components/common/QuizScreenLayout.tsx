import React from "react";
import {
  StyleSheet,
  View,
  FlatList,
  Animated,
  KeyboardAvoidingView,
  Platform,
} from "react-native";
import { Surface } from "react-native-paper";
import { spacing } from "../../theme/spacing";
import { quizScreenStyles } from "../../theme/quizStyles";
import { QuizButton } from "../QuizLayout";
import { useAppTheme } from "../../hooks/useAppTheme";

interface QuizScreenLayoutProps<T> {
  data: T[];
  renderItem: (info: { item: T; index: number }) => React.ReactElement;
  currentIndex: number;
  totalProblems: number;
  isFlipped: boolean;
  onFlip: () => void;
  onMomentumScrollEnd: () => void;
  // Shared logic from useQuizScreenLogic
  width: number;
  flatListRef: React.RefObject<FlatList<T> | null>;
  keyboardShift: Animated.Value;
  SHOULD_AVOID_KEYBOARD: boolean;
  onViewableItemsChanged: React.MutableRefObject<
    ((info: { viewableItems: import('react-native').ViewToken[]; changed: import('react-native').ViewToken[] }) => void) | undefined
  >;
  viewabilityConfig: React.MutableRefObject<import('react-native').ViewabilityConfig | undefined>;
}

const QuizScreenLayout = <T extends { id: string | number }>({
  data,
  renderItem,
  currentIndex,
  totalProblems,
  isFlipped,
  onFlip,
  onMomentumScrollEnd,
  width,
  flatListRef,
  keyboardShift,
  SHOULD_AVOID_KEYBOARD,
  onViewableItemsChanged,
  viewabilityConfig,
}: QuizScreenLayoutProps<T>) => {
  const theme = useAppTheme();

  const content = (
    <>
      <View style={styles.quizContentContainer}>
        <FlatList
          ref={flatListRef}
          data={data}
          renderItem={renderItem}
          keyExtractor={(item) => item.id.toString()}
          style={{paddingBottom: 40}}
          horizontal
          pagingEnabled
          showsHorizontalScrollIndicator={false}
          onViewableItemsChanged={onViewableItemsChanged.current}
          viewabilityConfig={viewabilityConfig.current}
          onMomentumScrollEnd={onMomentumScrollEnd}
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
        <QuizButton isFlipped={isFlipped} onPress={onFlip} />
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
  quizContentContainer: {
    // height: 480,
    position: "relative",
    justifyContent: "center",
    marginTop: spacing.md,
  },
  fixedButtonContainer: {
    // padding: spacing.md,
    // marginTop: spacing.lg,
    alignItems: "center",
  },
});

export default QuizScreenLayout;
