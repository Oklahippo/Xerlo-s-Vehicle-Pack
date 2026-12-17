# XVP repository guide

- Read README.md, CONTRIBUTING.md, docs/DEVELOPMENT.md and CHANGELOG.md before changing vehicle behavior. Check the active branch and local changes.
- Work from the target platform branch. Preserve release snapshots and existing tags. Keep changes scoped to the requested version.
- Keep the xvp namespace consistent. Do not ship test entry points, quick-play arguments, private paths, saves, dependency JARs or credentials.
- Use the Gradle wrapper and JDK 21 for the NeoForge 1.21.1 line. Run the asset checker on source and on the built JAR. Record which in-game checks were actually performed.
- Update developer notes when changing bone contracts, seat logic, compatibility or the release process. Preserve code and art licensing boundaries.
