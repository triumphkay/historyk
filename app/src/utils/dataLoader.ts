import keywordTypes from "../../assets/keyword-types.json";
import newWordsData from "../../assets/data.core.json";
import { TypeDetail } from "../types/TypeDetail";
import { NewWord } from "../types/NewWord";

export const loadNewWordData = async (): Promise<NewWord[]> => {
  const data = newWordsData as unknown as { items?: NewWord[] } | NewWord[];
  if (data && typeof data === 'object' && 'items' in data && Array.isArray(data.items)) {
    return data.items;
  }
  return data as NewWord[];
};

export const loadTypeDetails = (): TypeDetail[] => {
  const details = (keywordTypes as { "type-set": TypeDetail[] })["type-set"];
  return details || [];
};
