pluginManagement {
    repositories {
        maven { url = uri("https://maven.aliyun.com/repository/gradle-plugin") }
        maven { url = uri("https://maven.aliyun.com/repository/public") }
        gradlePluginPortal()
        maven {
            name = "MinecraftForge"
            url = uri("https://maven.minecraftforge.net/")
        }
        maven {
            url = uri("https://maven.parchmentmc.org")
        }
    }
    plugins {
        id("org.jetbrains.kotlin.jvm") version "2.0.0"
    }
}

if (file(".gradle/xvp-offline").isFile && !gradle.startParameter.isRefreshDependencies) {
    gradle.startParameter.isOffline = true
}

rootProject.name = "xvp"
