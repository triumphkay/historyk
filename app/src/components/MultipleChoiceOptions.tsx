import React from 'react';
import { View, StyleSheet, TouchableOpacity } from 'react-native';
import AppText from './common/AppText';
import { useAppTheme } from '../hooks/useAppTheme';
import { spacing } from '../theme/spacing';
import { typography } from '../theme/typography';

interface Props {
  options: string[];
  selectedAnswer: string;
  onSelect: (keyword: string) => void;
  splitAtSpace?: boolean;
  splitGovernmentOrKingOnly?: boolean;
}

const MultipleChoiceOptions: React.FC<Props> = ({
  options,
  selectedAnswer,
  onSelect,
  splitAtSpace = false,
  splitGovernmentOrKingOnly = false,
}) => {
  const theme = useAppTheme();
  const shouldSplitByRole = (option: string): boolean => {
    if (!splitGovernmentOrKingOnly) return false;
    if (!option.includes(' ')) return false;
    const parts = option.trim().split(/\s+/);
    if (parts.length < 2) return false;
    const head = parts[0];
    const tail = parts.slice(1).join(' ');

    // 기존 규칙: '왕' 또는 '정부'로 끝나는 경우
    if (/(?:왕|정부)$/.test(tail)) return true;

    // 추가 규칙: 조선/고려/대한제국 + '조', '종', '군'으로 끝나는 경우
    if ((head === '조선' || head === '고려' || head === '대한제국') && /(?:조|종|군)$/.test(tail)) {
      return true;
    }

    // 특정 예외 사례: 후백제 견훤, 후고구려 궁예
    const fullTrimmed = option.trim();
    if (fullTrimmed === '후백제 견훤' || fullTrimmed === '후고구려 궁예') {
      return true;
    }

    return false;
  };
  const rows = [
    [options[0], options[1]],
    [options[2], options[3]],
  ];

  return (
    <View style={styles.container}>
      {rows.map((row, rowIndex) => (
        <View key={rowIndex} style={styles.row}>
          {row.map((option, colIndex) => {
            if (!option) return <View key={colIndex} style={styles.option} />;
            const isThisSelected = option === selectedAnswer;

            return (
              <TouchableOpacity
                key={colIndex}
                style={[
                  styles.option,
                  {
                    backgroundColor: isThisSelected ? theme.colors.secondary : theme.colors.level2,
                  },
                ]}
                onPress={() => onSelect(option)}
                activeOpacity={0.7}
              >
                {(() => {
                  const shouldSplit = splitAtSpace || shouldSplitByRole(option);
                  const spaceIdx = shouldSplit ? option.indexOf(' ') : -1;
                  const textColor = isThisSelected ? theme.colors.onSecondary : theme.colors.level8;
                  if (spaceIdx === -1) {
                    return (
                      <AppText
                        style={[styles.optionText, { color: textColor }]}
                        numberOfLines={2}
                        ellipsizeMode="tail"
                      >
                        {option}
                      </AppText>
                    );
                  }
                  const eraPart = option.slice(0, spaceIdx);
                  const restPart = option.slice(spaceIdx + 1);
                  return (
                    <View style={{ alignItems: 'center' }}>
                      <AppText style={[styles.eraPartText, { color: textColor }]}>
                        {eraPart}
                      </AppText>
                      <AppText
                        style={[styles.optionText, { color: textColor }]}
                        numberOfLines={1}
                        ellipsizeMode="tail"
                      >
                        {restPart}
                      </AppText>
                    </View>
                  );
                })()}
              </TouchableOpacity>
            );
          })}
        </View>
      ))}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    gap: spacing.sm,
    paddingTop: 16,
  },
  row: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  option: {
    flex: 1,
    paddingVertical: spacing.sm / 2,
    paddingHorizontal: spacing.xs,
    borderRadius: spacing.xs,
    alignItems: "center",
    justifyContent: "center",
    minHeight: 48,
  },
  optionText: {
    fontSize: typography.sizes.md,
    textAlign: "center",
    fontWeight: "600",
  },
  eraPartText: {
    fontSize: typography.sizes.sm,
    fontWeight: "600",
    opacity: 0.5,
  },
});

export default MultipleChoiceOptions;
