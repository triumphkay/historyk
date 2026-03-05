import React from "react";
import { StyleSheet, View, ViewStyle } from "react-native";
import { Surface, useTheme } from "react-native-paper";
import { spacing } from "../../theme/spacing";
import { quizScreenStyles } from "../../theme/quizStyles";
import { colors } from "@theme/colors";

interface QuizCardLayoutProps {
  header?: React.ReactNode;
  body?: React.ReactNode;
  footer?: React.ReactNode;
  variant?: "front" | "back";
  style?: ViewStyle;
  cornerBadge?: React.ReactNode;
  bodyJustifyContent?: "center" | "flex-start";
}

const QuizCardLayout: React.FC<QuizCardLayoutProps> = ({
  header,
  body,
  footer,
  variant = "front",
  style,
  cornerBadge,
  bodyJustifyContent = "center",
}) => {
  const theme = useTheme();

  return (
    <Surface
      style={[
        quizScreenStyles.card,
        styles.card,
        variant === "front"
          ? { backgroundColor: colors.greyContainer }
          : { backgroundColor: colors.level8 },
        style,
        { padding: 0 } // Move padding to inner view
      ]}
      elevation={3}
    >
      <View 
        style={[
          { 
            flex: 1, 
            borderRadius: quizScreenStyles.card.borderRadius, 
            overflow: "hidden",
            padding: quizScreenStyles.card.padding,
            justifyContent: styles.card.justifyContent
          }
        ]}
      >
        {/* Header Section */}
        <View style={styles.header}>{header}</View>

        {/* Body Section (Centered) */}
        <View style={[styles.body, { justifyContent: bodyJustifyContent }]}>
          {body}
        </View>

        {/* Footer Section */}
        <View style={styles.footer}>{footer}</View>

        {/* Corner Badge */}
        {cornerBadge}
      </View>
    </Surface>
  );
};

const styles = StyleSheet.create({
  card: {
    height: "100%",
    justifyContent: "space-between",
  },
  backCard: {
    // padding: spacing.lg,
    // alignItems: "stretch",
    // justifyContent: "flex-start",
  },
  header: {
    // paddingTop: spacing.sm,
  },
  body: {
    
    // flex: 1,
    justifyContent: "center",
    alignItems: "center", // Default center, can be overridden by content style
  },
  footer: {
    // paddingBottom: spacing.md,
  },
});

export default QuizCardLayout;
