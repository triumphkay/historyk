const { readFileSync } = require("fs");
const path = require("path");

const packageJson = JSON.parse(
  readFileSync(path.join(__dirname, "package.json"), "utf8")
);
const version = packageJson.version;

// 버전 번호를 기반으로 Android versionCode와 iOS buildNumber 생성
// 예: 1.0.0 -> 1000000
const [major, minor, patch] = version.split(".").map(Number);
const versionCode = major * 1000000 + minor * 1000 + patch;

module.exports = {
  expo: {
    name: "키워드 한국사",
    slug: "history-keyword-quiz",
    version: version,
    sdkVersion: "54.0.0",
    orientation: "portrait",
    icon: "./assets/icon.png",
    userInterfaceStyle: "light",
    splash: {
      image: "./assets/splash.png",
      resizeMode: "cover",
      backgroundColor: "#d5d0c8",
    },
    assetBundlePatterns: ["**/*"],
    ios: {
      supportsTablet: false,
      bundleIdentifier: "com.triumphkay.historyk",
      buildNumber: String(versionCode),
      infoPlist: {
        ITSAppUsesNonExemptEncryption: false,
      },
    },
    android: {
      package: "com.triumphkay.historyk",
      adaptiveIcon: {
        foregroundImage: "./assets/android-adaptive-icon.png",
        backgroundColor: "#d5d0c8",
      },
      splash: {
        image: "./assets/android-adaptive-icon.png",
        resizeMode: "contain",
        backgroundColor: "#d5d0c8",
      },
      versionCode: versionCode,
      softwareKeyboardLayoutMode: "pan",
    },
    androidNavigationBar: {
      backgroundColor: "#D5D0C8",
      barStyle: "dark-content",
    },
    web: {
      bundler: "metro",
      favicon: "./assets/icon.png",
    },
    extra: {
      eas: {
        projectId: "d0ddfbbf-9d04-427d-850c-98567f6e6cf3",
      },
    },
  },
};
