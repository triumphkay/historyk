import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { NewWordEraItem } from '../types/NewWordEraItem';
import { useData } from './DataContext';
import { shuffle } from '../utils/random';
import keywordTypes from '../../assets/keyword-types.json';
import keyTimelineStruct from '../../assets/key-timeline.json';
import keyAgeStruct from '../../assets/key-age.json';
import { TypeDetail } from '../types/TypeDetail';
import { moveIndexToTail, partitionKnownIdsToTail } from '../utils/quizReorder';

export type QuizMode = 'era-only' | 'sub-era' | 'det-era' | 'random-sub-or-det';

export type ExtendedNewWordEraItem = NewWordEraItem & {
  selectedEraIndex: number;
  quizMode: QuizMode;
  selectedField: 'sub_era' | 'det_era' | null;
  options: string[];
  correctAnswerLabel: string;
};

interface NewWordEraQuizContextValue {
  problems: ExtendedNewWordEraItem[];
  currentProblem: ExtendedNewWordEraItem | null;
  selectedEraIndex: number;
  currentIndex: number;
  totalProblems: number;
  goToNext: () => void;
  goToPrevious: () => void;
  setCurrentIndex: (index: number) => void;
  loading: boolean;
  resetKey: number;
  cardStates: Record<number, { country: string; leader: string; year: string; month: string; isFlipped: boolean }>;
  updateCardState: (index: number, state: Partial<{ country: string; leader: string; year: string; month: string; isFlipped: boolean }>) => void;
  resetAllCards: () => void;
  deferKnownEnabled: boolean;
  setDeferKnownEnabled: (enabled: boolean) => void;
  sortByImportanceEnabled: boolean;
  setSortByImportanceEnabled: (enabled: boolean) => void;
  goToNextWithDeferral: (isKnown: boolean) => void;
  deferIndexToKnownTail: (index: number) => void;
  partitionKnownToTail: (knownIds: string[]) => void;
}

const NewWordEraQuizContext = createContext<NewWordEraQuizContextValue | undefined>(undefined);

const ageSensitiveSet: Set<string> = (() => {
  const entries = (keywordTypes as { 'type-set': TypeDetail[] })['type-set'] || [];
  const titles = entries
    .filter((entry) => entry?.age)
    .map((entry) => (entry?.title || '').trim())
    .filter(Boolean);
  return new Set(titles);
})();

const hasEraType = (types: string[]): boolean =>
  types.some((type) => ageSensitiveSet.has(type.trim()));

const hasValidEra = (item: NewWordEraItem): boolean =>
  item.era.length > 0 && item.era[0] !== '';

const selectRandomEraIndex = (eraArray: string[]): number => {
  if (eraArray.length === 0) return 0;
  return Math.floor(Math.random() * eraArray.length);
};

const determineQuizMode = (
  item: NewWordEraItem,
  eraIndex: number
): { mode: QuizMode; selectedField: 'sub_era' | 'det_era' | null } => {
  const hasSubEra = item.sub_era && item.sub_era[eraIndex] && item.sub_era[eraIndex].trim() !== '';
  const hasDetEra = item.det_era && item.det_era[eraIndex] && item.det_era[eraIndex].trim() !== '';

  if (hasSubEra && hasDetEra) {
    const selectedField = Math.random() < 0.5 ? 'sub_era' : 'det_era';
    return { mode: 'random-sub-or-det', selectedField };
  } else if (hasSubEra) {
    return { mode: 'sub-era', selectedField: null };
  } else if (hasDetEra) {
    return { mode: 'det-era', selectedField: null };
  } else {
    return { mode: 'era-only', selectedField: null };
  }
};

const generateOptions = (
  item: NewWordEraItem,
  eraIndex: number,
  mode: QuizMode,
  selectedField: 'sub_era' | 'det_era' | null
): { options: string[]; correctLabel: string } => {
  const correctEra = item.era[eraIndex];
  const correctSubEra = item.sub_era?.[eraIndex];
  const correctDetEra = item.det_era?.[eraIndex];

  if (mode === 'era-only') {
    const allNations = keyTimelineStruct.map((n) => n.nation);
    const distractors = shuffle(allNations.filter((n) => n !== correctEra)).slice(
      0,
      3
    );
    return {
      options: shuffle([correctEra, ...distractors]),
      correctLabel: correctEra,
    };
  }

  const targetNation = correctEra;

  if (mode === 'sub-era' || (mode === 'random-sub-or-det' && selectedField === 'sub_era')) {
    const entry = keyAgeStruct.find((v) => v.nation === targetNation);
    const pool = entry ? entry.periods : [];
    const correctLabel = `${targetNation} ${correctSubEra || ""}`.trim();

    // 같은 국가 시기를 오답으로 사용 (접두사: targetNation)
    const sameNationDistractors = shuffle(pool.filter((p) => p !== correctSubEra))
      .slice(0, 3)
      .map((p) => `${targetNation} ${p}`.trim());

    let allDistractors = [...sameNationDistractors];

    // 일제강점기의 경우 부족한 오답은 반드시 대한제국으로 채움
    if (allDistractors.length < 3 && targetNation === '일제강점기') {
      allDistractors.push('대한제국');
    }

    // 그래도 부족하면 다른 국가의 시기를 해당 국가명과 함께 사용 (예: "고려 후기")
    if (allDistractors.length < 3) {
      const otherLabels = keyAgeStruct
        .filter((v) => v.nation !== targetNation)
        .flatMap((v) => v.periods.map((p) => `${v.nation} ${p}`.trim()));
      const extra = shuffle(
        otherLabels.filter((l) => l !== correctLabel && !allDistractors.includes(l))
      ).slice(0, 3 - allDistractors.length);
      allDistractors = [...allDistractors, ...extra];
    }

    return {
      options: shuffle([correctLabel, ...allDistractors]),
      correctLabel,
    };
  }

  if (mode === 'det-era' || (mode === 'random-sub-or-det' && selectedField === 'det_era')) {
    const entry = keyTimelineStruct.find((v) => v.nation === targetNation);
    const pool = entry ? entry.list : [];
    const correctLabel = `${targetNation} ${correctDetEra || ""}`.trim();

    // 같은 국가 세부시기를 오답으로 사용
    const sameNationDistractors = shuffle(pool.filter((l) => l !== correctDetEra))
      .slice(0, 3)
      .map((l) => `${targetNation} ${l}`.trim());

    let allDistractors = [...sameNationDistractors];

    // 부족하면 다른 국가의 세부시기를 해당 국가명과 함께 사용
    if (allDistractors.length < 3) {
      const otherLabels = keyTimelineStruct
        .filter((v) => v.nation !== targetNation)
        .flatMap((v) => v.list.map((l) => `${v.nation} ${l}`.trim()));
      const extra = shuffle(
        otherLabels.filter((l) => l !== correctLabel && !allDistractors.includes(l))
      ).slice(0, 3 - allDistractors.length);
      allDistractors = [...allDistractors, ...extra];
    }

    return {
      options: shuffle([correctLabel, ...allDistractors]),
      correctLabel,
    };
  }

  return { options: [], correctLabel: "" };
};

export const NewWordEraQuizProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { rawData, dataLoading } = useData();
  const [problems, setProblems] = useState<ExtendedNewWordEraItem[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [resetKey, setResetKey] = useState(0);
  const [cardStates, setCardStates] = useState<Record<number, { country: string; leader: string; year: string; month: string; isFlipped: boolean }>>({});
  const [deferKnownEnabled, setDeferKnownEnabledState] = useState(false);
  const [sortByImportanceEnabled, setSortByImportanceEnabledState] = useState(false);

  useEffect(() => {
    if (dataLoading || rawData.length === 0) return;

    const eligible = rawData.filter((item) => hasEraType(item.types) && hasValidEra(item));
    const shuffled = shuffle(eligible);

    const extendedProblems = shuffled.map((item) => {
      const selectedEraIndex = selectRandomEraIndex(item.era);
      const { mode, selectedField } = determineQuizMode(item, selectedEraIndex);
      const { options, correctLabel } = generateOptions(
        item,
        selectedEraIndex,
        mode,
        selectedField
      );
      return {
        ...item,
        selectedEraIndex,
        quizMode: mode,
        selectedField,
        options,
        correctAnswerLabel: correctLabel,
      };
    });

    setProblems(extendedProblems);
  }, [rawData, dataLoading]);

  const updateCardState = (
    index: number,
    state: Partial<{ country: string; leader: string; year: string; month: string; isFlipped: boolean }>
  ) => {
    setCardStates((prev) => ({
      ...prev,
      [index]: {
        ...(prev[index] || { country: '', leader: '', year: '', month: '', isFlipped: false }),
        ...state,
      },
    }));
  };

  const resetAllCards = () => {
    setCardStates({});
  };

  const scoreSum = (item: ExtendedNewWordEraItem): number =>
    ((item.scores as Array<string | number>) || []).reduce<number>(
      (sum, val) => sum + (typeof val === 'number' ? val : Number(val) || 0),
      0
    );

  const sortByImportanceWithRandomTies = (
    items: ExtendedNewWordEraItem[]
  ): ExtendedNewWordEraItem[] =>
    [...items].sort((a, b) => {
      const diff = scoreSum(b) - scoreSum(a);
      return diff !== 0 ? diff : Math.random() - 0.5;
    });

  const setDeferKnownEnabled = (enabled: boolean) => {
    setDeferKnownEnabledState(enabled);
    if (!enabled && sortByImportanceEnabled) {
      setProblems((prev) => {
        const next = sortByImportanceWithRandomTies(prev);
        resetAllCards();
        setResetKey((value) => value + 1);
        return next;
      });
    }
  };

  const setSortByImportanceEnabled = (enabled: boolean) => {
    setSortByImportanceEnabledState(enabled);
    setProblems((prev) => {
      if (!prev.length) return prev;
      const next = enabled ? sortByImportanceWithRandomTies(prev) : [...prev];
      if (!enabled) {
        next.sort(() => Math.random() - 0.5);
      }
      resetAllCards();
      setResetKey((value) => value + 1);
      return next;
    });
  };

  const currentProblem = useMemo(() => {
    if (!problems.length) return null;
    return problems[currentIndex];
  }, [problems, currentIndex]);

  const goToNext = () => {
    if (currentIndex < problems.length - 1) {
      updateCardState(currentIndex, { isFlipped: false });
      setCurrentIndex((prev) => prev + 1);
      setResetKey((prev) => prev + 1);
    }
  };

  const goToNextWithDeferral = (isKnown: boolean) => {
    if (isKnown) {
      let reorderedLength = 0;
      setProblems((prev) => {
        if (prev.length <= 1) return prev;
        const reordered = moveIndexToTail(prev, currentIndex);
        reorderedLength = reordered.length;
        return reordered;
      });
      setCurrentIndex((prev) => (reorderedLength > 0 ? Math.min(prev, reorderedLength - 1) : 0));
      resetAllCards();
      setResetKey((prev) => prev + 1);
      return;
    }
    goToNext();
  };

  const deferIndexToKnownTail = (index: number) => {
    let reorderedLength = 0;
    setProblems((prev) => {
      if (prev.length <= 1) return prev;
      const reordered = moveIndexToTail(prev, index);
      reorderedLength = reordered.length;
      return reordered;
    });
    setCurrentIndex((prev) => (reorderedLength > 0 ? Math.min(prev, reorderedLength - 1) : 0));
    resetAllCards();
    setResetKey((prev) => prev + 1);
  };

  const partitionKnownToTail = (knownIds: string[]) => {
    setProblems((prev) => {
      return partitionKnownIdsToTail(prev, knownIds);
    });
    resetAllCards();
    setResetKey((prev) => prev + 1);
  };

  const goToPrevious = () => {
    if (currentIndex > 0) {
      updateCardState(currentIndex, { isFlipped: false });
      setCurrentIndex((prev) => prev - 1);
      setResetKey((prev) => prev + 1);
    }
  };

  const value: NewWordEraQuizContextValue = {
    problems,
    currentProblem,
    selectedEraIndex: currentProblem ? currentProblem.selectedEraIndex : 0,
    currentIndex,
    totalProblems: problems.length,
    goToNext,
    goToPrevious,
    setCurrentIndex,
    loading: dataLoading,
    resetKey,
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
  };

  return <NewWordEraQuizContext.Provider value={value}>{children}</NewWordEraQuizContext.Provider>;
};

export const useNewWordEraQuiz = (): NewWordEraQuizContextValue => {
  const context = useContext(NewWordEraQuizContext);
  if (!context) {
    throw new Error('useNewWordEraQuiz must be used within NewWordEraQuizProvider');
  }
  return context;
};
