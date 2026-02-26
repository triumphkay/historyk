import React, { createContext, useContext, useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

export type QuizInputMode = 'text' | 'multiple-choice';

const QUIZ_INPUT_MODE_KEY = '@settings/quizInputMode';

interface SettingsContextValue {
  quizInputMode: QuizInputMode;
  setQuizInputMode: (mode: QuizInputMode) => void;
}

const SettingsContext = createContext<SettingsContextValue | undefined>(undefined);

export const SettingsProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [quizInputMode, setQuizInputModeState] = useState<QuizInputMode>('multiple-choice');

  useEffect(() => {
    AsyncStorage.getItem(QUIZ_INPUT_MODE_KEY).then((value) => {
      if (value === 'multiple-choice' || value === 'text') {
        setQuizInputModeState(value);
      }
    });
  }, []);

  const setQuizInputMode = (mode: QuizInputMode) => {
    setQuizInputModeState(mode);
    AsyncStorage.setItem(QUIZ_INPUT_MODE_KEY, mode);
  };

  return (
    <SettingsContext.Provider value={{ quizInputMode, setQuizInputMode }}>
      {children}
    </SettingsContext.Provider>
  );
};

export const useSettings = (): SettingsContextValue => {
  const context = useContext(SettingsContext);
  if (!context) {
    throw new Error('useSettings must be used within SettingsProvider');
  }
  return context;
};
