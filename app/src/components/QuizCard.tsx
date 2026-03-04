import React, { useEffect, useMemo, useRef } from "react";
import { Platform, StyleSheet, View, useWindowDimensions } from "react-native";
import { Fontisto, MaterialIcons } from "@expo/vector-icons";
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
import { useQuiz } from "../context/QuizContext";
import { useSettings } from "../context/SettingsContext";
import { useQuizResult } from "../context/QuizResultContext";
import { POINT_COLOR_1, POINT_COLOR_3 } from "../theme";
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

const selectRandomDescriptions = (descriptions: string[], keyDesc: string[] = []) => {
  if (descriptions.length <= 3) {
    return descriptions;
  }
  const keySet = new Set(keyDesc);
  const keyCandidates = descriptions.filter((d) => keySet.has(d));
  const minKeyCount = Math.min(2, keyCandidates.length);
  const selected: string[] = [];

  if (minKeyCount > 0) {
    const shuffledKeys = shuffle(keyCandidates);
    for (const candidate of shuffledKeys) {
      if (selected.length >= minKeyCount) break;
      if (!selected.includes(candidate)) {
        selected.push(candidate);
      }
    }
  }

  const shuffled = shuffle(descriptions);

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
  const { width } = useWindowDimensions();
  const theme = useAppTheme();
  const navigation =
    useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const {
    cardStates,
    updateCardState,
    quizProblems,
    totalProblems,
    deferKnownEnabled,
  } = useQuiz();
  const { quizInputMode } = useSettings();
  const { recordResult, getResult, results } = useQuizResult();
  const hasRecordedRef = useRef(false);
  const hasEverCorrect = getResult(problem.id).correct > 0;
  const cardState = cardStates[index] || { answer: "", isFlipped: false };
  const { answer, isFlipped } = cardState;

  const isCorrect = useMemo(
    () =>
      problem
        ? answer.replace(/\s/g, "") === problem.keyword.replace(/\s/g, "")
        : false,
    [answer, problem]
  );

  useEffect(() => {
    if (isFlipped && answer && !hasRecordedRef.current) {
      hasRecordedRef.current = true;
      recordResult(problem.id, isCorrect);
    }
  }, [isFlipped]);

  useEffect(() => {
    // FlatList reuses item components; reset per-keyword record guard.
    hasRecordedRef.current = false;
  }, [problem.id]);

  const referenceEntries = useMemo(() => {
    if (!problem) {
      return [];
    }
    return mergeReferenceIds(problem.ref_id, problem.q_ref_id);
  }, [problem]);

  const referenceCount = referenceEntries.length;

  const displayDescriptions = useMemo(
    () => selectRandomDescriptions(problem?.descriptions || [], problem?.key_desc || []),
    [problem?.id, problem?.descriptions, problem?.key_desc]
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

  const knownIds = useMemo(
    () =>
      new Set(
        Object.entries(results)
          .filter(([, value]) => value.correct > 0)
          .map(([id]) => id)
      ),
    [results]
  );

  const numberingText = useMemo(() => {
    if (!deferKnownEnabled) {
      return `${index + 1} / ${totalProblems}`;
    }

    const isKnown = knownIds.has(problem.id);
    let knownTotal = 0;
    let unknownTotal = 0;
    let knownPosition = 0;
    let unknownPosition = 0;

    for (const item of quizProblems) {
      const itemKnown = knownIds.has(item.id);
      if (itemKnown) {
        knownTotal += 1;
        if (item.id === problem.id) knownPosition = knownTotal;
      } else {
        unknownTotal += 1;
        if (item.id === problem.id) unknownPosition = unknownTotal;
      }
    }

    const position = isKnown ? knownPosition : unknownPosition;
    const total = isKnown ? knownTotal : unknownTotal;
    return `${position > 0 ? position : 1} / ${total}`;
  }, [
    deferKnownEnabled,
    index,
    totalProblems,
    quizProblems,
    problem.id,
    knownIds,
  ]);

  const setAnswer = (text: string) => {
    updateCardState(index, { answer: text });
  };

  // --- Front Content ---
  const FrontHeader = (
    <View style={styles.cardHeader}>
      <View style={styles.importanceRow}>
        <PriorityMark scores={problem.scores} style={[styles.cardScore, hasEverCorrect ? { marginLeft: 20 } : null]} />
        <AppText
          style={[
            styles.numberingText,
            { color: theme.colors.onSurfaceVariant },
          ]}
        >
          {numberingText}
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
  const summaryWordBreakStyle =
    Platform.OS === "web" ? ({ wordBreak: "break-all" } as any) : null;

  // --- Back Content ---
  const BackHeader = (
    <View>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 4, opacity: hasEverCorrect ? 0.5 : 0, marginBottom: hasEverCorrect ? 16 : spacing.xs }}>
        <MaterialIcons name="check-circle-outline" size={16} color={backTextColor} />
        <AppText style={{ fontSize: typography.sizes.sm, color: backTextColor }}>
          아는 키워드
        </AppText>
      </View>
      <AppText
        style={{
          fontSize: typography.sizes.sm,
          color: isCorrect ? POINT_COLOR_3 : POINT_COLOR_1,
          marginBottom: spacing.xs,
          fontWeight: "700",
        }}
      >
        {isCorrect ? texts.componentContents.correct : ''}
      </AppText>

      <View style={styles.keywordRow}>
        <AppText style={[styles.answerKeyword, { color: theme.colors.secondary }]}>
          {problem.keyword}
        </AppText>
        {/* <IconButton
          icon="information-outline"
          size={20}
          iconColor={backTextColor}
          onPress={() => {
            navigation.navigate("KeywordDetail", {
              keyword: problem,
            });
          }}
          style={{ margin: 0 }}
        /> */}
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
    <View style={{ width: "100%", height: 142, overflow: "hidden" }}>
      <View style={{ height: 142, overflow: "hidden" }}>
        <DescriptionList
          variant="back"
          descriptions={[
            ...problem.descriptions.slice(0, 7),
            ...(problem.descriptions.length > 7 ? ["..."] : []),
          ]}
        />
      </View>
    </View>
  );

  const BackFooter = (
    <View >
      {problem.summary ? (
        <>
          <AppText
            numberOfLines={3}
            ellipsizeMode="tail"
            style={[
              {
                marginTop: spacing.sm,
                lineHeight: typography.sizes.xxl,
                fontSize: typography.sizes.sm,
                color: backTextColor,
                textAlign: "left",
                fontFamily: "NanumMyeongjo-400",
              },
              summaryWordBreakStyle,
            ]}
          >
            {problem.summary}
          </AppText>
          <AppText style={{marginBottom: spacing.md,
          fontSize: typography.sizes.xs,
              color: backTextColor,
              textAlign: "right",
              textDecorationLine: "underline"
              }}
              onPress={() => {
            navigation.navigate("KeywordDetail", {
              keyword: problem,
            });
          }}>더보기</AppText>
        </>
      ) : null}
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
                  splitGovernmentOrKingOnly={true}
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
            cornerBadge={hasEverCorrect ? (
              <View style={styles.cornerBadgeContainer} pointerEvents="none">
                <View style={[styles.cornerTriangle, { borderTopColor: POINT_COLOR_3 }]} />
                <MaterialIcons name="check-circle-outline" size={20} color="white" style={styles.cornerIcon} />
              </View>
            ) : undefined}
          />
        }
        backContent={
          <QuizCardLayout
            header={BackHeader}
            body={BackBody}
            footer={BackFooter}
            variant="back"
            style={styles.cardLayoutOverride}
            bodyJustifyContent="flex-start"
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
  cornerBadgeContainer: {
    position: "absolute",
    top: 0,
    left: 0,
  },
  cornerTriangle: {
    width: 0,
    height: 0,
    borderTopWidth: 60,
    borderRightWidth: 60,
    borderRightColor: "transparent",
  },
  cornerIcon: {
    position: "absolute",
    top: 7,
    left: 7,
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
    fontSize: typography.sizes.sm,
    fontWeight: "600",
    opacity: 0.7,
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
