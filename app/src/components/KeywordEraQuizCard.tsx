import React, { useEffect, useMemo, useRef } from "react";
import { Platform, StyleSheet, View, useWindowDimensions } from "react-native";
import { Fontisto, MaterialIcons, Octicons } from "@expo/vector-icons";
import { IconButton, TextInput } from "react-native-paper";
import { useAppTheme } from "../hooks/useAppTheme";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import TypeLabel from "./TypeLabel";
import PriorityMark from "./common/PriorityMark";
import DropdownSelect from "./DropdownSelect";
import DescriptionList from "./DescriptionList";
import {
  ExtendedNewWordEraItem,
  useNewWordEraQuiz,
} from "../context/NewWordEraQuizContext";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { typography } from "../theme/typography";
import { mergeReferenceIds } from "../utils/references";
import { parseYearParts } from "../utils/eraQuiz";
import keyTimelineStruct from "../../assets/key-timeline.json";
import keyAgeStruct from "../../assets/key-age.json";
import { TypeDetail } from "../types/TypeDetail";
import { quizScreenStyles, eraQuizStyles } from "../theme/quizStyles";
import { POINT_COLOR_1, POINT_COLOR_2, POINT_COLOR_3 } from "../theme";
import FlipCard from "./common/FlipCard";
import QuizCardLayout from "./common/QuizCardLayout";
import AppText from "./common/AppText";
import texts from "../../assets/texts.json";
import { useSettings } from "../context/SettingsContext";
import { useQuizResult } from "../context/QuizResultContext";
import MultipleChoiceOptions from "./MultipleChoiceOptions";

interface Props {
  problem: ExtendedNewWordEraItem;
  index: number;
  totalProblems: number;
  onNext?: () => void;
  onPrev?: () => void;
}

const KeywordEraQuizCard: React.FC<Props> = ({ problem, index, totalProblems, onNext, onPrev }) => {
  const { width } = useWindowDimensions();
  const theme = useAppTheme();
  const navigation =
    useNavigation<NativeStackNavigationProp<RootStackParamList>>();
  const { cardStates, updateCardState, problems, deferKnownEnabled } =
    useNewWordEraQuiz();
  const { quizInputMode } = useSettings();
  const { recordResult, getResult, results } = useQuizResult();
  const hasEverCorrect = getResult(problem.id).correct > 0;
  const hasRecordedRef = useRef(false);
  const cardState = cardStates[index] || {
    country: "",
    leader: "",
    year: "",
    month: "",
    isFlipped: false,
  };
  const { country, leader, year, month, isFlipped } = cardState;

  const selectedEraIndex = problem.selectedEraIndex;
  const quizMode = problem.quizMode;

  const selectedEra = useMemo(() => {
    if (!problem || !problem.era[selectedEraIndex]) return "";
    return problem.era[selectedEraIndex];
  }, [problem, selectedEraIndex]);

  const selectedDetEra = useMemo(() => {
    if (!problem || !problem.det_era[selectedEraIndex]) return "";
    return problem.det_era[selectedEraIndex];
  }, [problem, selectedEraIndex]);

  const selectedSubEra = useMemo(() => {
    if (!problem || !problem.sub_era || !problem.sub_era[selectedEraIndex])
      return "";
    return problem.sub_era[selectedEraIndex];
  }, [problem, selectedEraIndex]);

  // Determine what to show based on quiz mode
  const showEraDropdown = quizMode === "era-only";
  const showSubEraDropdown =
    quizMode === "sub-era" ||
    (quizMode === "random-sub-or-det" && problem.selectedField === "sub_era");
  const showDetEraDropdown =
    quizMode === "det-era" ||
    (quizMode === "random-sub-or-det" && problem.selectedField === "det_era");

  const countryOptions = useMemo(
    () => Array.from(new Set(keyTimelineStruct.map((item) => item.nation))),
    []
  );

  const leaderOptions = useMemo(() => {
    const targetEra = showEraDropdown ? country : selectedEra;

    if (showSubEraDropdown) {
      // Use key-age.json for eras/periods
      const entry = (keyAgeStruct as any[]).find(
        (item) => item.nation === targetEra
      );
      return entry ? entry.periods : [];
    } else {
      // Use key-timeline.json for rulers/leaders (det-era)
      const entry = keyTimelineStruct.find((item) => item.nation === targetEra);
      return entry ? entry.list : [];
    }
  }, [showEraDropdown, country, selectedEra, showSubEraDropdown]);

  // Auto-initialize country when era is fixed
  useEffect(() => {
    if (!showEraDropdown && !country) {
      updateCardState(index, { country: selectedEra });
    }
  }, [showEraDropdown, selectedEra, country, index, updateCardState]);

  const yearParts = useMemo(
    () => parseYearParts(problem?.years || ""),
    [problem]
  );
  const referenceEntries = useMemo(
    () => mergeReferenceIds(problem?.ref_id || [], problem?.q_ref_id || []),
    [problem]
  );


  const handleNumericChange = (value: string, length: number) =>
    value.replace(/[^0-9]/g, "").slice(0, length);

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

    for (const item of problems) {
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
    problems,
    problem.id,
    knownIds,
  ]);

  const setCountry = (val: string) => updateCardState(index, { country: val });
  const setLeader = (val: string) => updateCardState(index, { leader: val });
  const setYear = (val: string) => updateCardState(index, { year: val });
  const setMonth = (val: string) => updateCardState(index, { month: val });

  // Has the user provided an answer for the active field?
  const hasAnswered = showEraDropdown ? Boolean(country) : Boolean(leader);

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
      <TypeLabel
        types={problem.types}
        preferEraType={true}
        useAgeQuestion={true}
      />
    </View>
  );

  const FrontBody = (
    <AppText style={[styles.keyword]}>
      {problem.keyword}
      {problem.era_script &&
      problem.era_script.length > 0 &&
      problem.era_script[0]
        ? ` ${problem.era_script[0]}`
        : ""}
    </AppText>
  );

  const correctOption = useMemo(() => {
    if (quizInputMode === "multiple-choice" && problem.correctAnswerLabel) {
      return problem.correctAnswerLabel;
    }
    if (showEraDropdown) return selectedEra;
    if (showSubEraDropdown) return selectedSubEra;
    if (showDetEraDropdown) return selectedDetEra;
    return "";
  }, [
    quizInputMode,
    problem.correctAnswerLabel,
    showEraDropdown,
    selectedEra,
    showSubEraDropdown,
    selectedSubEra,
    showDetEraDropdown,
    selectedDetEra,
  ]);

  const currentAnswer = useMemo(() => {
    if (showEraDropdown) return country;
    if (showSubEraDropdown) return leader;
    if (showDetEraDropdown) return leader;
    return "";
  }, [showEraDropdown, country, showSubEraDropdown, leader, showDetEraDropdown]);

  const isCorrect = useMemo(() => {
    return currentAnswer === correctOption;
  }, [currentAnswer, correctOption]);

  useEffect(() => {
    if (isFlipped && hasAnswered && !hasRecordedRef.current) {
      hasRecordedRef.current = true;
      recordResult(problem.id, isCorrect);
    }
  }, [isFlipped]);

  useEffect(() => {
    // FlatList reuses item components; reset per-keyword record guard.
    hasRecordedRef.current = false;
  }, [problem.id]);

  const handleSelectOption = (option: string) => {
    if (currentAnswer === option) {
      updateCardState(index, { isFlipped: true });
    } else {
      if (showEraDropdown) {
        setCountry(option);
      } else {
        setLeader(option);
      }
    }
  };

  const MultipleChoiceFooter = (
    <View style={{ marginTop: spacing.xs }}>
      <MultipleChoiceOptions
        options={problem.options}
        selectedAnswer={currentAnswer}
        onSelect={handleSelectOption}
        splitAtSpace={true}
      />
    </View>
  );

  const DropdownFooter = (
    <View style={eraQuizStyles.dropdownRow}>
      {showEraDropdown ? (
        // Mode 1: era-only - show single eras dropdown
        <DropdownSelect
          label={texts.timelinedQuiz.era}
          value={country}
          options={countryOptions}
          onSelect={setCountry}
          disabled={false}
        />
      ) : showSubEraDropdown ? (
        // Mode 2 or 4 (sub_era): show fixed era + active sub_era
        <>
          <DropdownSelect
            label={texts.timelinedQuiz.era}
            value={selectedEra} // Uses the correct answer as fixed value
            options={countryOptions}
            onSelect={() => {}} // No-op
            disabled={true}
          />
          <DropdownSelect
            label={texts.timelinedQuiz.subEra}
            value={leader}
            options={leaderOptions}
            onSelect={setLeader}
            disabled={false}
          />
        </>
      ) : showDetEraDropdown ? (
        // Mode 3 or 4 (det_era): show fixed era + active det_era
        <>
          <DropdownSelect
            label={texts.timelinedQuiz.era}
            value={selectedEra} // Uses the correct answer as fixed value
            options={countryOptions}
            onSelect={() => {}} // No-op
            disabled={true}
          />
          <DropdownSelect
            label={
              selectedEra === "대한민국"
                ? texts.componentContents.typeGoverment
                : texts.componentContents.typeKing
            }
            value={leader}
            options={leaderOptions}
            onSelect={setLeader}
            disabled={false}
          />
        </>
      ) : null}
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
          color: POINT_COLOR_3,
          marginBottom: spacing.xs,
          fontWeight: "700",
        }}
      >
        {isCorrect ? texts.componentContents.correct : ''}
      </AppText>

      <View style={styles.keywordRow}>
        <AppText style={[styles.answerKeyword, { color: theme.colors.secondary }]}>
          {problem.keyword}
          {problem.era_script &&
      problem.era_script.length > 0 &&
      problem.era_script[0]
        ? ` ${problem.era_script[0]}`
        : ""}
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

  const BackBody = useMemo(() => {
    // Build all era combinations
    const eraCount = problem.era?.length || 0;
    const eraCombinations: string[] = [];

    for (let i = 0; i < eraCount; i++) {
      const era = problem.era[i] || "";
      const subEra = problem.sub_era?.[i] || "";
      const detEra = problem.det_era?.[i] || "";

      const parts = [era, subEra, detEra].filter(Boolean);
      if (parts.length > 0) {
        const text = parts.join(" ");
        // First item: no parentheses, subsequent items: add parentheses
        eraCombinations.push(i === 0 ? text : `(${text})`);
      }
    }

    return (
      <View style={{ width: "100%", alignItems: "center" }}>
        <View style={styles.eraInfoContainer}>
          <AppText style={[styles.eraText, { color: backTextColor, textAlign: "center" }]}>
            {eraCombinations.join("\n")}
          </AppText>
          {problem.years && (
            <AppText
              style={{
                color: backTextColor,
                fontSize: 24,
                fontWeight: 200,
                marginTop: 8,
                textAlign: "center",
              }}
            >
              {problem.years}
            </AppText>
          )}
        </View>
      {/* <DescriptionList descriptions={problem.descriptions} /> */}
      </View>
    );
  }, [problem, backTextColor]);

  const BackFooter = (
    <View>
      {problem.summary ? (
        <>
          <AppText
            numberOfLines={3}
            ellipsizeMode="tail"
            style={[
              {
                marginBottom: spacing.sm,
                lineHeight: typography.sizes.xxl,
                fontSize: typography.sizes.sm,
                color: backTextColor,
                fontFamily: "NanumMyeongjo-400",
              },
              summaryWordBreakStyle,
            ]}
          >
            {problem.summary}
          </AppText>
          <AppText
            style={{
              marginBottom: spacing.md,
              fontSize: typography.sizes.xs,
              color: backTextColor,
              textAlign: "right",
              textDecorationLine: "underline",
            }}
            onPress={() => {
              navigation.navigate("KeywordDetail", {
                keyword: problem,
              });
            }}
          >
            더보기
          </AppText>
        </>
      ) : null}
      <View style={styles.infoRowBottom}>
        <PriorityMark
          scores={problem.scores}
          textStyle={[styles.importanceText, { color: backTextColor }]}
        />
        <AppText style={[styles.referenceCountText, { color: backTextColor }]}>
          {texts.componentContents.count}: {referenceEntries.length}
          {texts.componentContents.countTimes}
        </AppText>
      </View>
    </View>
  );

  return (
    <View
      style={{
        width: width,
        paddingHorizontal: spacing.md,
        justifyContent: "center",
      }}
    >
      <FlipCard
        height={440}
        isFlipped={isFlipped}
        frontContent={
          <QuizCardLayout
            header={FrontHeader}
            body={FrontBody}
            footer={
              quizInputMode === "multiple-choice"
                ? MultipleChoiceFooter
                : DropdownFooter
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
          />
        }
      />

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
  ...quizScreenStyles,
  ...eraQuizStyles,
  cardLayoutOverride: {
    padding: 22,
    // height: 440, // Controlled by FlipCard height prop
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
    // marginBottom: 0,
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
    marginBottom: 12,
  },
  infoRowBottom: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: spacing.sm,
    paddingHorizontal: spacing.sm,
  },
  importanceText: {
    // fontSize: typography.sizes.sm,
  },
  referenceCountText: {
    fontSize: typography.sizes.sm,
  },
  resultText: {
    fontSize: typography.sizes.md,
    marginBottom: spacing.xs,
  },
  eraInfoContainer: {
    justifyContent: "center",
    alignItems: "center",
  },
  eraText: {
    fontSize: typography.sizes.xxl,
    fontWeight: 600,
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

export default KeywordEraQuizCard;
