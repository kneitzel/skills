# Optional Java measurements

Plain ticket evidence needs Python 3.11+ and Git. Java checks require a local
JDK on PATH. The example uses JDK 25. Markdown verification and HTML rendering
also need Pandoc. No command installs missing tools.

| Request | Local prerequisites |
| --- | --- |
| Classes and methods | Track each Java source with `--track` at start. The bundled declaration reader uses `java` and the JDK compiler API. |
| Dependencies and diagrams | Compile both revisions with `javac -g` or the project build. Retain the matching class files at each snapshot. Use `jdeps` from the same JDK. |
| Loaded class identity | Add `--loaded-class NAME CLASS_DIRECTORY_OR_JAR` for each expected class. The launcher checks the JVM class-load log and artifact bytes. |
| Class, method, line and branch coverage | Use matching debug bytecode, a fresh execution file per command, JaCoCo 0.8.16 runtime agent and core, and ASM, ASM Tree and ASM Commons 9.11.1. |

## Local paths

Set these environment variables **before** invoking the suite. Only use
reviewed, trusted JARs. They contain executable code. Keep the same environment
through start, update and review. Prefer absolute paths for libraries.

| Variable | Default |
| --- | --- |
| `DOCUMENTATION_CLASSES` | `target/classes` relative to the checkout. Use one directory inside that checkout. |
| `DOCUMENTATION_MAVEN_REPOSITORY` | `~/.m2/repository`, with Maven layout |
| `DOCUMENTATION_JACOCO_AGENT` | `org.jacoco.agent-0.8.16-runtime.jar` in the cache |
| `DOCUMENTATION_JACOCO_CORE` | `org.jacoco.core-0.8.16.jar` in the cache |
| `DOCUMENTATION_ASM` | `asm-9.11.1.jar` in the cache |
| `DOCUMENTATION_ASM_TREE` | `asm-tree-9.11.1.jar` in the cache |
| `DOCUMENTATION_ASM_COMMONS` | `asm-commons-9.11.1.jar` in the cache |

Each JAR override takes precedence over the cache. To compare classes, compile
the starting version **before** [starting the journal](journal.md). For a planned
new source, track its path before creating it. Recompile after editing. From the
same invocation directory, run the reviewed application or test command.

```text
python -I SUITE document-ticket update OUT --check launcher --instrument java --loaded-class Example target/classes -- java -cp target/classes Example
python -I SUITE document-ticket review OUT
```

Use `--instrument maven` only with a single Surefire fork and no existing
`argLine`. For an already instrumented process use `--jacoco FILE` with a
fresh destination under OUT instead of automatic instrumentation. Keep raw
execution data and technical reports local.

The eight boolean settings under `[analysis]` are `classes`, `methods`,
`dependencies`, `diagrams`, `class_coverage`, `method_coverage`, `line_coverage`
and `branch_coverage`. Presentation settings are independent. Check the review
and technical report for missing tools, stale files, excluded runs, gaps and
zero denominators. A hit only measures executed instructions on a changed line.
Read the assertion before inferring which behavior is verified.
