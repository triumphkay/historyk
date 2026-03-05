import React, { createContext, useContext, useEffect, useState } from 'react';
import { NewWord } from '../types/NewWord';
import { loadNewWordData } from '../utils/dataLoader';

interface DataContextValue {
  rawData: NewWord[];
  dataLoading: boolean;
}

const DataContext = createContext<DataContextValue | undefined>(undefined);

export const DataProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [rawData, setRawData] = useState<NewWord[]>([]);
  const [dataLoading, setDataLoading] = useState(true);

  useEffect(() => {
    loadNewWordData()
      .then((data) => {
        setRawData(data);
      })
      .catch((err) => {
        console.error('Failed to load quiz data:', err);
      })
      .finally(() => {
        setDataLoading(false);
      });
  }, []);

  return (
    <DataContext.Provider value={{ rawData, dataLoading }}>
      {children}
    </DataContext.Provider>
  );
};

export const useData = (): DataContextValue => {
  const context = useContext(DataContext);
  if (!context) {
    throw new Error('useData must be used within DataProvider');
  }
  return context;
};
