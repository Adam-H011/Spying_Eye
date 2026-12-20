# Licensing review · 2.5.1

The [MIT license](../LICENSE) applies to original software, including the renderer, terminal integration and updater. It does not grant rights to underlying third-party designs, names, logos, media or dependencies. See [component notices](../THIRD_PARTY_NOTICES.md) for the bundled software.

## Decisions for the maintainer

- **Character designs.** The 36 anime themes include recognizable patterns such as Sharingan and Rinnegan (Naruto), Upper Moon inscriptions (Demon Slayer), Kakugan (Tokyo Ghoul), Six Eyes (Jujutsu Kaisen), Geass (Code Geass), star eyes (Oshi no Ko) and cybernetic details (Cyberpunk: Edgerunners). No permission record or assessment establishing a basis for distributing those depictions was found in the project. Procedural rendering and exclusion of private references do not settle that question.
- **Names and presentation.** Review character and series identifiers in the selector, documentation and gallery for possible confusion about endorsement. The project describes itself as unofficial.
- **Media.** Review rights for existing previews, clips, fonts and artwork separately from source code and executables. The release preparation leaves promotional files unchanged.
- **Dependencies.** Keep the notices with native packages. Confirm the terms of the exact bundled compression libraries against the final build inventory. The Windows build now excludes Microsoft CRT DLLs and relies on a separately installed runtime.

Record the distribution basis, scope and any required attribution for each applicable use before deciding whether to publish. Keep confidential permissions and reference images outside Git. These are licensing questions. [Technical validation](VALIDATION.md) records test results separately.
