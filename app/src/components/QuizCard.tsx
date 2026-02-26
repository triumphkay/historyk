import React, { useMemo } from "react";
import { StyleSheet, View, useWindowDimensions } from "react-native";
import { Fontisto } from "@expo/vector-icons";
import { IconButton, TextInput } from "react-native-paper";
import AppText from "./common/AppText";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import DescriptionList from "./DescriptionList";
import PriorityMark from "./common/PriorityMark";
import TypeLabel from "./TypeLabel";
import MultipleChoiceOptions from "./MultipleChoiceOptions";
import { QuizItem } from "../types/QuizItem";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { typography } from "../theme/typography";
import { mergeReferenceIds } from "../utils/references";
import { quizScreenStyles } from "../theme/quizStyles";
import { useQuiz } from "../context/QuizContext";
import { useSettings } from "../context/SettingsContext";
import { POINT_COLOR_1 } from "../theme";
import { useAppTheme } from "../hooks/useAppTheme";
import FlipCard from "./common/FlipCard";
import QuizCardLayout from "./common/QuizCardLayout";
import { shuffle } from "../utils/random";
import { pickDisplayType } from "../utils/types";
import typeMetadata from "../../assets/keyword-types.json";
import texts from "../../assets/texts.json";

interface Props {
  problem: QuizItem;
  index: number;
  onNext?: () => void;
  onPrev?: () => void;
}

const selectRandomDescriptions = (descriptions: string[]) => {
  if (descriptions.length <= 3) {
    return descriptions;
  }
  const shuffled = shuffle(descriptions);
  const selected: string[] = [];

  // 1. Try to pick distinct hints (filtering out substrings)
  for (const candidate of shuffled) {
    if (selected.length >= 3) break;

    let isRedundant = false;
    let replaceIndex = -1;

    for (let i = 0; i < selected.length; i++) {
      const existing = selected[i];
      // If existing contains candidate (existing is better/longer), skip candidate
      if (existing.includes(candidate)) {
        isRedundant = true;
        break;
      }
      // If candidate contains existing (candidate is better/longer), replace existing
      if (candidate.includes(existing)) {
        isRedundant = true;
        replaceIndex = i;
        break;
      }
    }

    if (replaceIndex !== -1) {
      selected[replaceIndex] = candidate;
    } else if (!isRedundant) {
      selected.push(candidate);
    }
  }

  // 2. If we still don't have 3 hints, fill with remaining ones regardless of redundancy
  if (selected.length < 3) {
    for (const candidate of shuffled) {
      if (selected.length >= 3) break;
      if (!selected.includes(candidate)) {
        selected.push(candidate);
      }
    }
  }

  return selected;
};

const typeDetails = (typeMetadata as { "type-set": any[] })["type-set"];

const generateOptions = (
  problem: QuizItem,
  allProblems: QuizItem[]
): string[] => {
  const primaryType = pickDisplayType(problem.types);
  const detail = typeDetails.find((d) => d.title === primaryType);
  const targetQuestion = detail?.question;

  const others = allProblems.filter((p) => p.id !== problem.id);

  // 1. Same exact question group (Best distractors)
  // e.g. If question is "Who is the king?", pick other keywords that also result in "Who is the king?"
  const sameQuestionGroup = others.filter((p) => {
    const pType = pickDisplayType(p.types);
    const pDetail = typeDetails.find((d) => d.title === pType);
    return pDetail?.question === targetQuestion;
  });

  // 2. Same-nation group: for keywords like "신라 법흥왕", prioritize distractors
  // from the same nation (e.g. other "신라 ..." keywords in the same question group)
  const nationPrefix = problem.keyword.includes(" ")
    ? problem.keyword.split(" ")[0]
    : null;
  const sameNationGroup = nationPrefix
    ? sameQuestionGroup.filter((p) => p.keyword.startsWith(nationPrefix + " "))
    : [];

  const distractorsPool = [
    ...shuffle(sameNationGroup),
    ...shuffle(sameQuestionGroup),
    ...shuffle(others),
  ];

  // Remove duplicates while maintaining order
  const uniqueDistractors: string[] = [];
  const seenKeywords = new Set<string>();
  seenKeywords.add(problem.keyword);

  for (const p of distractorsPool) {
    if (uniqueDistractors.length >= 3) break;
    if (!seenKeywords.has(p.keyword)) {
      uniqueDistractors.push(p.keyword);
      seenKeywords.add(p.keyword);
    }
  }

  return shuffle([problem.keyword, ...uniqueDistractors]);
};

const QuizCard: React.FC<Props> = ({ problem, index, onNext, onPrev }) => {
  const { width, height: screenHeight } = useWindowDimensions();
  const theme = useAppTheme();
  const navigation =
    useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const { cardStates, updateCardState, quizProblems, totalProblems } = useQuiz();
  const { quizInputMode } = useSettings();
  const cardState = cardStates[index] || { answer: "", isFlipped: false };
  const { answer, isFlipped } = cardState;

  const isCorrect = useMemo(
    () =>
      problem
        ? answer.replace(/\s/g, "") === problem.keyword.replace(/\s/g, "")
        : false,
    [answer, problem]
  );

  const referenceEntries = useMemo(() => {
    if (!problem) {
      return [];
    }
    return mergeReferenceIds(problem.ref_id, problem.q_ref_id);
  }, [problem]);

  const referenceCount = referenceEntries.length;

  const displayDescriptions = useMemo(
    () => selectRandomDescriptions(problem?.descriptions || []),
    [problem?.id, problem?.descriptions]
  );

  const answerLength = useMemo(() => {
    if (!problem) return 0;
    return problem.keyword.replace(/[ ·.]/g, "").length;
  }, [problem]);

  const multipleChoiceOptions = useMemo(
    () => generateOptions(problem, quizProblems),
    [problem.id, quizProblems]
  );

  const cardHeight = 440;

  const setAnswer = (text: string) => {
    updateCardState(index, { answer: text });
  };

  // --- Front Content ---
  const FrontHeader = (
    <View style={styles.cardHeader}>
      <View style={styles.importanceRow}>
        <PriorityMark scores={problem.scores} style={styles.cardScore} />
        <AppText
          style={[
            styles.numberingText,
            { color: theme.colors.onSurfaceVariant },
          ]}
        >
          {index + 1} / {totalProblems}
        </AppText>
      </View>
      <TypeLabel types={problem.types} />
    </View>
  );

  const FrontBody = <DescriptionList
        descriptions={displayDescriptions}
        variant="front"
        centered={true}
      />;

  const TextFrontFooter = (
    <View>
      <AppText
        style={{
          fontSize: 12,
          marginBottom: 4,
          marginLeft: 4,
        }}
      >
        {texts.componentContents.answer} ({answerLength}
        {texts.componentContents.textLength})
      </AppText>
      <TextInput
        mode="flat"
        value={answer}
        onChangeText={setAnswer}
        placeholder={texts.keywordQuiz.writeHere}
        placeholderTextColor={theme.colors.level4}
        textColor={POINT_COLOR_1}
        style={{
          textAlign: "center",
          fontSize: typography.sizes.lg,
          height: 42,
          backgroundColor: theme.colors.level2,
          borderTopRightRadius: spacing.reg,
          borderTopLeftRadius: spacing.reg,
        }}
      />
    </View>
  );

  const backTextColor = theme.colors.level3;

  // --- Back Content ---
  const BackHeader = (
    <View>
      <AppText
        style={[
          styles.resultText,
          {
            color: backTextColor,
            opacity: answer && answer.trim().length > 0 ? 1 : 0,
          },
        ]}
      >
        {isCorrect
          ? texts.componentContents.correct
          : texts.componentContents.notCorrect}
      </AppText>

      <View style={styles.keywordRow}>
        <AppText style={[styles.answerKeyword, { color: theme.colors.secondary }]}>
          {problem.keyword}
        </AppText>
        <IconButton
          icon="information-outline"
          size={20}
          iconColor={backTextColor}
          onPress={() => {
            navigation.navigate("KeywordDetail", {
              keyword: problem,
            });
          }}
          style={{ margin: 0 }}
        />
      </View>

      <IconButton
        icon={({ color }) => (
          <Fontisto name="undo" size={18} color={color} />
        )}
        size={24}
        iconColor={backTextColor}
        onPress={() => updateCardState(index, { isFlipped: false })}
        style={styles.flipBackButton}
      />
    </View>
  );

  const BackBody = (
    <View style={{ width: "100%", maxHeight: 150, overflow: "hidden" }}>
      <DescriptionList
        variant="back"
        descriptions={[
          ...problem.descriptions.slice(0, 7),
          ...(problem.descriptions.length > 7 ? ["..."] : []),
        ]}
      />
    </View>
  );

  const BackFooter = (
    <View style={styles.infoRowBottom}>
      <PriorityMark
        scores={problem.scores}
        textStyle={[styles.importanceText, { color: backTextColor }]}
      />
      <AppText style={[styles.referenceCountText, { color: backTextColor }]}>
        {texts.componentContents.count}: {referenceCount}
        {texts.componentContents.countTimes}
      </AppText>
    </View>
  );

  return (
    <View style={{ width: width, paddingHorizontal: spacing.md, justifyContent: "center" }}>
      {/* Left Hint Arrow */}
      {index > 0 && (
        <View style={[styles.sideHint, styles.leftHint]}>
          <IconButton
            icon="chevron-left"
            size={32}
            iconColor={theme.colors.onSurfaceVariant}
            style={styles.navIconHint}
            onPress={onPrev}
          />
        </View>
      )}

      <FlipCard
        height={cardHeight}
        isFlipped={isFlipped}
        frontContent={
          <QuizCardLayout
            header={FrontHeader}
            body={FrontBody}
            footer={
              quizInputMode === "multiple-choice" ? (
                <MultipleChoiceOptions
                  options={multipleChoiceOptions}
                  selectedAnswer={answer}
                  onSelect={(keyword) => {
                    if (answer === keyword) {
                      updateCardState(index, { isFlipped: true });
                    } else {
                      setAnswer(keyword);
                    }
                  }}
                />
              ) : (
                TextFrontFooter
              )
            }
            variant="front"
            style={styles.cardLayoutOverride}
          />
        }
        backContent={
          <QuizCardLayout
            header={BackHeader}
            body={BackBody}
            footer={BackFooter}
            variant="back"
            style={styles.cardLayoutOverride}
          />
        }
      />

      {/* Right Hint Arrow */}
      {index < totalProblems - 1 && (
        <View style={[styles.sideHint, styles.rightHint]}>
          <IconButton
            icon="chevron-right"
            size={32}
            iconColor={theme.colors.onSurfaceVariant}
            style={styles.navIconHint}
            onPress={onNext}
          />
        </View>
      )}
      </View>
    );
};

const styles = StyleSheet.create({
  cardLayoutOverride: {
    padding: 22,
  },
  cardHeader: {
    // Removed paddingTop to keep total padding at exactly 22px
    marginBottom: 0,
  },
  importanceRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  numberingText: {
    fontSize: typography.sizes.xs,
    fontWeight: "600",
  },
  cardScore: {
    marginBottom: 0,
  },
  answerKeyword: {
    fontFamily: "NanumMyeongjo-800",
    fontSize: 30,
  },
  keywordRow: {
    flexDirection: "row",
    alignItems: "center",
  },
  infoRowBottom: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: spacing.sm,
    paddingHorizontal: spacing.sm,
  },
  importanceText: {
    fontSize: typography.sizes.sm,
  },
  referenceCountText: {
    fontSize: typography.sizes.sm,
  },
  resultText: {
    fontSize: typography.sizes.md,
    marginBottom: spacing.xs,
  },
  sideHint: {
    position: "absolute",
    zIndex: 10,
    top: "50%",
    marginTop: -44, // Refined position
  },
  leftHint: {
    left: 0,
  },
  rightHint: {
    right: 0,
  },
  navIconHint: {
    backgroundColor: "transparent",
    opacity: 0.2,
  },
  flipBackButton: {
    position: "absolute",
    top: -spacing.sm,
    right: -spacing.sm,
    margin: 0,
  },
});

export default QuizCard;
