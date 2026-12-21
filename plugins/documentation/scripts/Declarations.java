import com.sun.source.tree.ClassTree;
import com.sun.source.tree.CompilationUnitTree;
import com.sun.source.tree.MethodTree;
import com.sun.source.tree.Tree;
import com.sun.source.util.JavacTask;
import com.sun.source.util.TreeScanner;
import com.sun.source.util.Trees;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.stream.Collectors;
import javax.tools.ToolProvider;

/** Reads Java declarations without running project annotation processors or compiling the source. */
class Declarations {
    /**
     * Prints declaration kinds, owners, signatures, line numbers and syntax digests.
     * @param args Java source paths
     * @throws Exception if a source cannot be read or parsed
     */
    public static void main(String[] args) throws Exception {
        var compiler = ToolProvider.getSystemJavaCompiler();
        try (var files = compiler.getStandardFileManager(null, null, StandardCharsets.UTF_8)) {
            var task = (JavacTask) compiler.getTask(null, files, diagnostic -> {
                if (diagnostic.getKind() == javax.tools.Diagnostic.Kind.ERROR) {
                    throw new IllegalArgumentException("Invalid Java at line " + diagnostic.getLineNumber());
                }
            }, List.of("-proc:none"), null, files.getJavaFileObjects(args));
            for (var unit : task.parse()) {
                var prefix = unit.getPackageName() == null ? "" : unit.getPackageName() + ".";
                new TreeScanner<Void, String>() {
                    /**
                     * Records a class and descends into its members.
                     * @param tree class declaration
                     * @param parent package or enclosing name prefix
                     * @return no result after visiting member types
                     */
                    @Override public Void visitClass(ClassTree tree, String parent) {
                        String owner = parent + tree.getSimpleName();
                        emit(task, unit, tree, "class", owner, owner);
                        return super.visitClass(tree, owner + "$");
                    }

                    /**
                     * Records a method without visiting local classes.
                     * @param tree method declaration
                     * @param parent enclosing name prefix
                     * @return no result after recording the method
                     */
                    @Override public Void visitMethod(MethodTree tree, String parent) {
                        String owner = parent.substring(0, parent.length() - 1);
                        String params = tree.getParameters().stream().map(p -> p.getType().toString())
                                .collect(Collectors.joining(","));
                        emit(task, unit, tree, "method", owner, owner + "." + tree.getName() + "(" + params + ")");
                        return null;
                    }
                }.scan(unit, prefix);
            }
        }
    }

    /**
     * Records the original line span and a normalized syntax fingerprint.
     * @param task parser session
     * @param unit source file
     * @param node declaration
     * @param kind declaration kind
     * @param owner binary name of the type
     * @param key stable declaration name within the source
     */
    private static void emit(JavacTask task, CompilationUnitTree unit, Tree node, String kind, String owner, String key) {
        var positions = Trees.instance(task).getSourcePositions();
        var lines = unit.getLineMap();
        try {
            var hash = MessageDigest.getInstance("SHA-256").digest(node.toString().getBytes(StandardCharsets.UTF_8));
            System.out.printf("%s\t%s\t%s\t%d\t%d\t%s%n", kind, owner, key.replaceAll("\\s+", " "),
                    lines.getLineNumber(positions.getStartPosition(unit, node)),
                    lines.getLineNumber(positions.getEndPosition(unit, node) - 1), HexFormat.of().formatHex(hash));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
