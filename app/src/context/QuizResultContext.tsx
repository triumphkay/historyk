import React, { createContext, useContext, useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

const STORAGE_KEY = '@historyk/quiz_results';

export type KeywordResult = { correct: number; incorrect: number };
type QuizResults = Record<string, KeywordResult>;

interface QuizResultContextValue {
  results: QuizResults;
  recordResult: (id: string, isCorrect: boolean) => void;
  getResult: (id: string) => KeywordResult;
  clearResults: () => void;
}

const QuizResultContext = createContext<QuizResultContextValue | undefined>(undefined);

export const QuizResultProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [results, setResults] = useState<QuizResults>({});

  useEffect(() => {
    AsyncStorage.getItem(STORAGE_KEY).then((raw) => {
      if (raw) {
        try {
          setResults(JSON.parse(raw));
        } catch {}
      }
    });
  }, []);

  const recordResult = (id: string, isCorrect: boolean) => {
    setResults((prev) => {
      const cur = prev[id] ?? { correct: 0, incorrect: 0 };
      const next: QuizResults = {
        ...prev,
        [id]: {
          correct: cur.correct + (isCorrect ? 1 : 0),
          incorrect: cur.incorrect + (isCorrect ? 0 : 1),
        },
      };
      AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      return next;
    });
  };

  const getResult = (id: string): KeywordResult =>
    results[id] ?? { correct: 0, incorrect: 0 };

  const clearResults = () => {
    setResults({});
    AsyncStorage.removeItem(STORAGE_KEY);
  };

  return (
    <QuizResultContext.Provider value={{ results, recordResult, getResult, clearResults }}>
      {children}
    </QuizResultContext.Provider>
  );
};

export const useQuizResult = (): QuizResultContextValue => {
  const context = useContext(QuizResultContext);
  if (!context) {
    throw new Error('useQuizResult must be used within QuizResultProvider');
  }
  return context;
};
