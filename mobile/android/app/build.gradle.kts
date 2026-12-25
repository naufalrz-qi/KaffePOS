import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// Kunci rilis, dibuat sekali dan tidak masuk git (mobile/README.md). Build debug tetap jalan tanpa file ini.
val releaseKey = Properties().apply {
    rootProject.file("key.properties").takeIf { it.exists() }?.reader()?.use { load(it) }
}

android {
    namespace = "arunika.kaffe"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = "arunika.kaffe"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = 26 // PRD §12: Android 8+
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        create("release") {
            // Tanpa key.properties, build rilis harus gagal: APK berkunci lain tidak bisa meng-update app di HP kasir.
            storeFile = file(releaseKey.getProperty("storeFile") ?: "key.properties belum dibuat, lihat mobile README.md")
            storePassword = releaseKey.getProperty("storePassword")
            keyAlias = "kaffepos"
            keyPassword = releaseKey.getProperty("storePassword") // PKCS12: satu password untuk keduanya
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("release")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
