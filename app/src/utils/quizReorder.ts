export interface ItemWithId {
  id: string;
}

export const moveIndexToTail = <T,>(items: T[], index: number): T[] => {
  if (index < 0 || index >= items.length) return items;
  const current = items[index];
  return [...items.slice(0, index), ...items.slice(index + 1), current];
};

export const partitionKnownIdsToTail = <T extends ItemWithId>(
  items: T[],
  knownIds: string[]
): T[] => {
  if (items.length <= 1 || knownIds.length === 0) return items;
  const knownSet = new Set(knownIds);
  const unknown = items.filter((item) => !knownSet.has(item.id));
  const known = items.filter((item) => knownSet.has(item.id));
  return [...unknown, ...known];
};
