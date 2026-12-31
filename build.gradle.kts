plugins {
    eclipse
    idea
    id("net.minecraftforge.gradle") version "6.0.54"
    id("org.spongepowered.mixin") version "0.7.38"
    id("org.parchmentmc.librarian.forgegradle") version "1.+"
    id("org.jetbrains.kotlin.jvm") version "2.0.0"
}

version = project.property("mod_version") as String
group = "tech.xvp"

java {
    toolchain.languageVersion.set(JavaLanguageVersion.of(17))
}

minecraft {
    mappings("parchment", "2023.08.13-1.20.1")
    copyIdeResources.set(true)

    runs {
        all {
            mods { create("xvp") { source(sourceSets.main.get()) } }
            workingDirectory(project.file("run"))
            property("forge.logging.markers", "REGISTRIES")
            property("forge.logging.console.level", "info")
            property("mixin.env.remapRefMap", "true")
            property("mixin.env.refMapRemappingFile", "${projectDir}/build/createSrgToMcp/output.srg")
            property("geckolib.disable_examples", "true")
            args("--mixin.config=xvp.mixins.json")
        }

        create("client")
        create("server") { args("nogui") }
    }
}

repositories {
    mavenLocal()
    maven { url = uri("https://maven.aliyun.com/repository/public") }
    maven {
        url = uri("https://maven.createmod.net")
    }
    flatDir {
        dir("libs")
    }
    maven {
        url = uri("https://maven.theillusivec4.top/")
        content {
            includeGroup("top.theillusivec4.curios")
        }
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
        url = uri("https://cursemaven.com")
        content {
            includeGroup("curse.maven")
        }
    }
    maven {
        name = "Kotlin for Forge"
        url = uri("https://thedarkcolour.github.io/KotlinForForge/")
    }
    maven {
        name = "MinecraftForge"
        url = uri("https://maven.minecraftforge.net/")
    }
    maven {
        url = uri("https://maven.parchmentmc.org")
    }
}

dependencies {
    minecraft("net.minecraftforge:forge:1.20.1-47.2.0")
    compileOnly(files("libs/mae.jar"))
    annotationProcessor("org.spongepowered:mixin:0.8.5:processor")

    // SBW uses the Kotlin for Forge mod loader.
    implementation("thedarkcolour:kotlinforforge:4.11.0")
    // Local development classpath for bundled SBW libraries.
    implementation(fg.deobf("top.theillusivec4.curios:curios-forge:5.14.1+1.20.1"))
    implementation(fg.deobf("software.bernie.geckolib:geckolib-forge-1.20.1:4.4.9"))
    implementation(fg.deobf("com.eliotlash.mclib:mclib:20"))

    implementation(fg.deobf("localmods:superbwarfare:0.8.9.2"))
    implementation(fg.deobf("localmods:sbm:2.5.1"))
}
tasks.withType<JavaCompile>().configureEach { options.encoding = "UTF-8" }

tasks.processResources {
    filteringCharset = "UTF-8"
    val values = project.properties.filterKeys { it.startsWith("mod_") || it.endsWith("_version_range") }
    inputs.properties(values)
    filesMatching(listOf("META-INF/mods.toml", "XVP.md")) { expand(values) }
}
tasks.jar {
    manifest.attributes["MixinConfigs"] = "xvp.mixins.json"
    archiveFileName.set("XVP-$version-mc1.20.1-Forge-sbw0.8.9.2.jar")
    finalizedBy("reobfJar")
}
