import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { QuizItem } from '../types/QuizItem';
import { useData } from './DataContext';
import { prepareNewWordProblems, prepareNewWordQuizProblems } from '../utils/filters';

interface QuizContextValue {
  problems: QuizItem[];
  quizProblems: QuizItem[];
  currentProblem: QuizItem | null;
  currentIndex: number;
  totalProblems: number;
  goToNext: () => void;
  goToPrevious: () => void;
  setCurrentIndex: (index: number) => void;
  loading: boolean;
  sortedProblems: Record<'alphabetical' | 'importance', QuizItem[]>;
  cardStates: Record<number, { answer: string; isFlipped: boolean }>;
  updateCardState: (index: number, state: Partial<{ answer: string; isFlipped: boolean }>) => void;
  resetAllCards: () => void;
}

const QuizContext = createContext<QuizContextValue | undefined>(undefined);

export const QuizProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { rawData, dataLoading } = useData();
  const [problems, setProblems] = useState<QuizItem[]>([]);
  const [sortedProblems, setSortedProblems] = useState<Record<'alphabetical' | 'importance', QuizItem[]>>({
    alphabetical: [],
    importance: [],
  });
  const [quizProblems, setQuizProblems] = useState<QuizItem[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [cardStates, setCardStates] = useState<Record<number, { answer: string; isFlipped: boolean }>>({});

  useEffect(() => {
    if (dataLoading || rawData.length === 0) return;

    const allPrepared = prepareNewWordProblems(rawData);
    const quizPrepared = prepareNewWordQuizProblems(rawData);

    const alphabetical = [...allPrepared].sort((a, b) =>
      a.keyword.localeCompare(b.keyword, 'ko')
    );

    const importance = [...allPrepared].sort((a, b) => {
      const scoreA = (a.scores || []).reduce<number>(
        (sum, val) => sum + (typeof val === 'number' ? val : Number(val) || 0),
        0
      );
      const scoreB = (b.scores || []).reduce<number>(
        (sum, val) => sum + (typeof val === 'number' ? val : Number(val) || 0),
        0
      );
      return scoreB - scoreA;
    });

    setProblems(allPrepared);
    setSortedProblems({ alphabetical, importance });
    setQuizProblems(quizPrepared);
  }, [rawData, dataLoading]);

  const updateCardState = (index: number, state: Partial<{ answer: string; isFlipped: boolean }>) => {
    setCardStates((prev) => ({
      ...prev,
      [index]: {
        ...(prev[index] || { answer: '', isFlipped: false }),
        ...state,
      },
    }));
  };

  const resetAllCards = () => {
    setCardStates({});
  };

  const currentProblem = useMemo(() => {
    if (!quizProblems.length) return null;
    return quizProblems[currentIndex];
  }, [currentIndex, quizProblems]);

  const goToNext = () => {
    if (currentIndex < quizProblems.length - 1) {
      updateCardState(currentIndex, { isFlipped: false, answer: "" });
      setCurrentIndex((prev) => prev + 1);
    }
  };

  const goToPrevious = () => {
    if (currentIndex > 0) {
      updateCardState(currentIndex, { isFlipped: false, answer: "" });
      setCurrentIndex((prev) => prev - 1);
    }
  };

  const value: QuizContextValue = {
    problems,
    quizProblems,
    currentProblem,
    currentIndex,
    totalProblems: quizProblems.length,
    goToNext,
    goToPrevious,
    setCurrentIndex,
    loading: dataLoading,
    sortedProblems,
    cardStates,
    updateCardState,
    resetAllCards,
  };

  return <QuizContext.Provider value={value}>{children}</QuizContext.Provider>;
};

export const useQuiz = (): QuizContextValue => {
  const context = useContext(QuizContext);
  if (!context) {
    throw new Error('useQuiz must be used within QuizProvider');
  }
  return context;
};
