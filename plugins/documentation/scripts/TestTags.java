import com.sun.source.tree.AnnotationTree;
import com.sun.source.tree.AssignmentTree;
import com.sun.source.tree.ClassTree;
import com.sun.source.tree.LiteralTree;
import com.sun.source.tree.MethodTree;
import com.sun.source.tree.ModifiersTree;
import com.sun.source.util.JavacTask;
import com.sun.source.util.TreeScanner;
import com.sun.source.util.Trees;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import javax.tools.ToolProvider;

/** Reads Jupiter method metadata from source without executing application code. */
class TestTags {
    /** Jupiter method annotations understood by the documentation convention. */
    private static final Set<String> TESTS = Set.of("Test", "RepeatedTest", "TestTemplate",
            "ParameterizedTest", "TestFactory");

    /**
     * Accepts simple names and fully qualified Jupiter annotation names.
     * @param annotation source annotation
     * @return the name after removing a Jupiter package prefix
     */
    private static String name(AnnotationTree annotation) {
        return annotation.getAnnotationType().toString().replaceFirst("^org[.]junit[.]jupiter[.](api|params)[.]", "");
    }

    /**
     * Reads literal, method-level requirement tags. Ignores ordinary grouping tags.
     * @param modifiers declaration modifiers
     * @return requirement identifiers in declaration order
     */
    private static List<String> tags(ModifiersTree modifiers) {
        var ids = new ArrayList<String>();
        for (var annotation : modifiers.getAnnotations()) {
            if (!name(annotation).equals("Tag") || annotation.getArguments().size() != 1) continue;
            var value = annotation.getArguments().get(0);
            if (value instanceof AssignmentTree assignment) value = assignment.getExpression();
            if (value instanceof LiteralTree literal && literal.getValue() instanceof String id
                    && id.matches("[A-Z][A-Z0-9]*-[0-9]+")) ids.add(id);
        }
        return ids;
    }

    /**
     * Reads UTF-8 paths, one per line, and prints file index, span, name and tags for each test.
     * @param args unused
     * @throws Exception on unreadable or invalid source
     */
    public static void main(String[] args) throws Exception {
        var paths = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8)).lines().toList();
        var compiler = ToolProvider.getSystemJavaCompiler();
        try (var files = compiler.getStandardFileManager(null, null, StandardCharsets.UTF_8)) {
            var task = (JavacTask) compiler.getTask(null, files, diagnostic -> {
                if (diagnostic.getKind() == javax.tools.Diagnostic.Kind.ERROR)
                    throw new IllegalArgumentException(diagnostic.toString());
            }, List.of("-proc:none"), null, files.getJavaFileObjectsFromStrings(paths));
            var positions = Trees.instance(task).getSourcePositions();
            for (var unit : task.parse()) {
                var file = unit.getSourceFile().getName();
                var index = paths.indexOf(file);
                if (index < 0) throw new IllegalArgumentException(file);
                var lines = unit.getLineMap();
                new TreeScanner<Void, String>() {
                    /** {@inheritDoc} */
                    @Override public Void visitClass(ClassTree tree, String parent) {
                        if (!tags(tree.getModifiers()).isEmpty())
                            throw new IllegalArgumentException("Move requirement tags to methods in " + file);
                        return super.visitClass(tree, parent + tree.getSimpleName() + ".");
                    }

                    /** {@inheritDoc} */
                    @Override public Void visitMethod(MethodTree method, String parent) {
                        var mods = method.getModifiers();
                        var ids = tags(mods);
                        var key = parent + method.getName();
                        if (mods.getAnnotations().stream().map(TestTags::name).anyMatch(TESTS::contains)) {
                            System.out.printf("%d\t%d\t%d\t%s\t%s%n", index,
                                    lines.getLineNumber(positions.getStartPosition(unit, method)),
                                    lines.getLineNumber(positions.getEndPosition(unit, method) - 1),
                                    key, String.join(" ", ids));
                        } else if (!ids.isEmpty()) {
                            throw new IllegalArgumentException("Requirement tag on non-test " + key + " in " + file);
                        }
                        return null;
                    }
                }.scan(unit, "");
            }
        }
    }
}
