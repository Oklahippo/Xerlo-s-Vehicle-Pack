plugins {
    idea
    id("java-library")
    id("net.neoforged.moddev") version "2.0.80"
}

version = "${project.property("mod_version")}-mc${project.property("minecraft_version")}"
group = "tech.xvp"

base {
    archivesName.set("XVP-NeoForge-sbw0.8.9.2")
}

java {
    toolchain.languageVersion.set(JavaLanguageVersion.of(21))
}

repositories {
    maven { url = uri("https://maven.aliyun.com/repository/public") }
    mavenCentral()

    flatDir {
        dir("libs")
    }

    maven {
        name = "GeckoLib"
        url = uri("https://dl.cloudsmith.io/public/geckolib3/geckolib/maven/")
        content {
            includeGroupByRegex("software\\.bernie.*")
            includeGroup("com.eliotlash.mclib")
        }
    }

    maven {
        name = "Kotlin for Forge"
        url = uri("https://thedarkcolour.github.io/KotlinForForge/")
        content {
            includeGroup("thedarkcolour")
        }
    }

    maven {
        url = uri("https://maven.theillusivec4.top/")
        content {
            includeGroup("top.theillusivec4.curios")
        }
    }
}

neoForge {
    version = project.property("neo_version") as String

    parchment {
        mappingsVersion = project.property("parchment_mappings_version") as String
        minecraftVersion = project.property("parchment_minecraft_version") as String
    }

    runs {
        create("client") {
            client()
        }

        create("server") {
            server()
            programArgument("--nogui")
        }

        configureEach {
            systemProperty("forge.logging.markers", "REGISTRIES")
            logLevel = org.slf4j.event.Level.DEBUG

            // Enable enhanced class redefinition on compatible JetBrains runtimes.
            jvmArguments.addAll(
                "-XX:+IgnoreUnrecognizedVMOptions",
                "-XX:+AllowEnhancedClassRedefinition"
            )
        }
    }

    mods {
        create(project.property("mod_id") as String) {
            sourceSet(sourceSets.main.get())
        }
    }
}

dependencies {
    // SBW provides the nested model and animation libraries at runtime.
    compileOnly(files("libs/superbwarfare-0.8.9.2.jar"))
    runtimeOnly(files("libs/superbwarfare-0.8.9.2.jar"))

    compileOnly(files("libs/sbm.jar", "libs/mae.jar"))

    // Keep the development runtime aligned with the tested modpack.
    compileOnly("software.bernie.geckolib:geckolib-neoforge-1.21.1:4.7.5")
    runtimeOnly("software.bernie.geckolib:geckolib-neoforge-1.21.1:4.7.5")

    compileOnly("thedarkcolour:kotlinforforge-neoforge:5.10.0")
    runtimeOnly("thedarkcolour:kotlinforforge-neoforge:5.10.0")

    compileOnly("top.theillusivec4.curios:curios-neoforge:9.2.0+1.21.1")
    runtimeOnly("top.theillusivec4.curios:curios-neoforge:9.2.0+1.21.1")
}

tasks.withType<JavaCompile> {
    options.encoding = "UTF-8"
}

tasks.named<ProcessResources>("processResources") {
    val props = mapOf(
        "minecraft_version" to project.property("minecraft_version"),
        "minecraft_version_range" to project.property("minecraft_version_range"),
        "neo_version" to project.property("neo_version"),
        "neo_version_range" to project.property("neo_version_range"),
        "loader_version_range" to project.property("loader_version_range"),
        "mod_id" to project.property("mod_id"),
        "mod_name" to project.property("mod_name"),
        "mod_license" to project.property("mod_license"),
        "mod_version" to project.property("mod_version"),
        "mod_authors" to project.property("mod_authors"),
        "mod_description" to project.property("mod_description")
    )
    inputs.properties(props)
    filesMatching(listOf("META-INF/neoforge.mods.toml", "XVP.md")) {
        expand(props)
    }
}

tasks.jar {
    archiveFileName.set("XVP-$version-NeoForge-sbw0.8.9.2.jar")
}
