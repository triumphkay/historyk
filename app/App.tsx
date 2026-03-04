import React, { useEffect } from "react";
import { View, Platform } from "react-native";
import * as SplashScreen from "expo-splash-screen";
import { NavigationContainer } from "@react-navigation/native";
import {
  createNativeStackNavigator,
  NativeStackHeaderProps,
} from "@react-navigation/native-stack";
import { Appbar, PaperProvider, Text } from "react-native-paper";
import { ThemeProvider } from "styled-components/native";
import { useFonts } from "expo-font";
import {
  NotoSansKR_200ExtraLight,
  NotoSansKR_400Regular,
  NotoSansKR_600SemiBold,
  NotoSansKR_800ExtraBold,
} from "@expo-google-fonts/noto-sans-kr";
import {
  NanumMyeongjo_400Regular,
  NanumMyeongjo_800ExtraBold,
} from "@expo-google-fonts/nanum-myeongjo";
import HomeScreen from "./src/screens/HomeScreen";
import KeywordListScreen from "./src/screens/KeywordListScreen";
import QuizScreen from "./src/screens/QuizScreen";
import KeywordEraQuizScreen from "./src/screens/KeywordEraQuizScreen";
import SettingsScreen from "./src/screens/SettingsScreen";
import KeywordDetailScreen from "./src/screens/KeywordDetailScreen";
import { DataProvider } from "./src/context/DataContext";
import { QuizProvider } from "./src/context/QuizContext";
import { NewWordEraQuizProvider } from "./src/context/NewWordEraQuizContext";
import { SettingsProvider } from "./src/context/SettingsContext";
import { QuizResultProvider } from "./src/context/QuizResultContext";
import { RootStackParamList } from "./src/types/navigation";
import { lightTheme } from "./src/theme";
import { styledTheme } from "./src/theme/styledTheme";
import { useAppTheme } from "./src/hooks/useAppTheme";
import texts from "./assets/texts.json";

const Stack = createNativeStackNavigator<RootStackParamList>();

const getScreenTitle = (routeName: string): string => {
  switch (routeName) {
    case "Home":
      return texts.subTitle;
    case "KeywordList":
      return texts.keywordList.headTitle;
    case "Quiz":
      return texts.keywordQuiz.headTitle;
    case "KeywordEraQuizScreen":
      return texts.timelinedQuiz.headTitle;
    case "KeywordDetail":
      return texts.keywordDetails.headTitle;
    case "Settings":
      return texts.settings.headTitle;
    default:
      return texts.subTitle;
  }
};

const NavigationHeader: React.FC<NativeStackHeaderProps> = ({
  navigation,
  route,
  options,
}) => {
  const theme = useAppTheme();
  const isHome = route.name === "Home";

  const title = getScreenTitle(route.name);



  if (isHome) {
    return null;
  }

  return (
    <View style={{ width: "100%", backgroundColor: theme.colors.level3 }}>
      <Appbar.Header mode="small" style={{ backgroundColor: "transparent" }}>
        <Appbar.BackAction onPress={() => navigation.goBack()} />
        <View
          style={{
            flex: 1,
            alignItems: "center",
            justifyContent: "center",
            position: "absolute",
            left: 0,
            right: 0,
            pointerEvents: "none",
          }}
        >
          <Text variant="titleLarge" style={{ color: theme.colors.primary }}>
            {title}
          </Text>
        </View>
        <View style={{ flex: 1 }} />
        {options.headerRight ? (
          // Render the component returned by headerRight
          // @ts-ignore
          options.headerRight({})
        ) : (
          <View style={{ width: 48 }} />
        )}
      </Appbar.Header>
    </View>
  );
};

const AppNavigator = () => (
  <NavigationContainer>
    <Stack.Navigator
      initialRouteName="Home"
      screenOptions={{
        header: (props) => <NavigationHeader {...props} />,
      }}
    >
      <Stack.Screen
        name="Home"
        component={HomeScreen}
        options={{ title: texts.main.headTitle }}
      />
      <Stack.Screen
        name="KeywordList"
        component={KeywordListScreen}
        options={{ title: texts.keywordList.headTitle }}
      />
      <Stack.Screen
        name="Quiz"
        component={QuizScreen}
        options={{ title: texts.keywordQuiz.headTitle }}
      />
      <Stack.Screen
        name="KeywordEraQuizScreen"
        component={KeywordEraQuizScreen}
        options={{ title: texts.timelinedQuiz.headTitle }}
      />
      <Stack.Screen
        name="KeywordDetail"
        component={KeywordDetailScreen}
        options={{ title: texts.keywordDetails.headTitle }}
      />
      <Stack.Screen
        name="Settings"
        component={SettingsScreen}
        options={{ title: texts.settings.headTitle }}
      />
    </Stack.Navigator>
  </NavigationContainer>
);

const ThemedApp: React.FC = () => {
  const [fontsLoaded] = useFonts({
    "NotoSansKR-200": NotoSansKR_200ExtraLight,
    "NotoSansKR-400": NotoSansKR_400Regular,
    "NotoSansKR-600": NotoSansKR_600SemiBold,
    "NotoSansKR-800": NotoSansKR_800ExtraBold,
    "NanumMyeongjo-400": NanumMyeongjo_400Regular,
    "NanumMyeongjo-800": NanumMyeongjo_800ExtraBold,
  });

  // Add global CSS for Korean word-break on web
  useEffect(() => {
    if (Platform.OS === "web") {
      const style = document.createElement("style");
      style.innerHTML = `
        * {
          word-break: keep-all;
          overflow-wrap: break-word;
          font-family: 'NotoSansKR-400', sans-serif;
        }
      `;
      document.head.appendChild(style);
      return () => {
        document.head.removeChild(style);
      };
    }
  }, []);

  // Keep the splash screen visible while we fetch resources
  useEffect(() => {
    async function prepare() {
      try {
        await SplashScreen.preventAutoHideAsync();
      } catch (e) {
        console.warn(e);
      }
    }
    prepare();
  }, []);

  useEffect(() => {
    if (fontsLoaded) {
      const hideSplash = async () => {
        if (Platform.OS === "ios") {
          setTimeout(async () => {
            await SplashScreen.hideAsync();
          }, 1000);
        } else {
          await SplashScreen.hideAsync();
        }
      };
      hideSplash();
    }
  }, [fontsLoaded]);

  // Always use light theme
  const currentTheme = lightTheme;

  if (!fontsLoaded) {
    return null;
  }

  return (
    <ThemeProvider theme={styledTheme}>
      <PaperProvider theme={currentTheme}>
        <SettingsProvider>
          <DataProvider>
            <QuizResultProvider>
              <QuizProvider>
                  <NewWordEraQuizProvider>
                  <AppNavigator />
                </NewWordEraQuizProvider>
              </QuizProvider>
            </QuizResultProvider>
          </DataProvider>
        </SettingsProvider>
      </PaperProvider>
    </ThemeProvider>
  );
};

export default function App() {
  return <ThemedApp />;
}
