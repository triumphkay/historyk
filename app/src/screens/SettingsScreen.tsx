import React from "react";
import { StyleSheet, View } from "react-native";
import { Surface, SegmentedButtons, useTheme } from "react-native-paper";
import AppText from "../components/common/AppText";
import { NativeStackScreenProps } from "@react-navigation/native-stack";
import { RootStackParamList } from "../types/navigation";
import { spacing } from "../theme/spacing";
import { typography } from "../theme/typography";
import { useSettings, QuizInputMode } from "../context/SettingsContext";
import texts from "../../assets/texts.json";

type Props = NativeStackScreenProps<RootStackParamList, "Settings">;

const SettingsScreen: React.FC<Props> = () => {
  const theme = useTheme();
  const { quizInputMode, setQuizInputMode } = useSettings();

  return (
    <Surface
      style={[styles.container, { backgroundColor: theme.colors.background }]}
    >
      <AppText style={[styles.title, { color: theme.colors.onSurface }]}>
        {texts.settings.headTitle}
      </AppText>

      <View style={styles.section}>
        <AppText style={[styles.sectionLabel, { color: theme.colors.onSurfaceVariant }]}>
          {texts.settings.quizModeLabel}
        </AppText>
        <SegmentedButtons
          value={quizInputMode}
          onValueChange={(value) => setQuizInputMode(value as QuizInputMode)}
          buttons={[
            { value: "text", label: texts.settings.quizModeText },
            { value: "multiple-choice", label: texts.settings.quizModeMultipleChoice },
          ]}
        />
      </View>
    </Surface>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: spacing.lg,
  },
  title: {
    fontSize: typography.sizes.xl,
    fontWeight: "bold",
    marginBottom: spacing.lg,
  },
  section: {
    marginBottom: spacing.lg,
    gap: spacing.sm,
  },
  sectionLabel: {
    fontSize: typography.sizes.sm,
    marginBottom: spacing.xs,
  },
});

export default SettingsScreen;
