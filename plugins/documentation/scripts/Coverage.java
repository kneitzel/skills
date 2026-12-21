import java.io.File;
import java.io.IOException;
import org.jacoco.core.analysis.Analyzer;
import org.jacoco.core.analysis.CoverageBuilder;
import org.jacoco.core.tools.ExecFileLoader;

/** Exports per-method counters with original source lines for the ticket's class files. */
class Coverage {
    /**
     * Rejects empty execution data and incompatible bytecode before reporting counters.
     * @param args execution data followed by compiled classes
     * @throws IOException if the input is unreadable or inconsistent
     */
    public static void main(String[] args) throws IOException {
        var data = new ExecFileLoader();
        data.load(new File(args[0]));
        var store = data.getExecutionDataStore();
        if (store.getContents().isEmpty()) {
            throw new IOException("No probes");
        }
        var report = new CoverageBuilder();
        var analyzer = new Analyzer(store, report);
        for (int i = 1; i < args.length; i++) {
            analyzer.analyzeAll(new File(args[i]));
        }
        if (!report.getNoMatchClasses().isEmpty()) {
            throw new IOException("Class mismatch");
        }
        for (var type : report.getClasses()) {
            if (type.getSourceFileName() == null || type.getFirstLine() < 1) {
                throw new IOException("Missing line information");
            }
            for (var method : type.getMethods()) {
                for (int n = method.getFirstLine(); n <= method.getLastLine(); n++) {
                    var line = method.getLine(n);
                    if (line.getInstructionCounter().getTotalCount() > 0) {
                        var branches = line.getBranchCounter();
                        System.out.printf("%s\t%s\t%d\t%d\t%d\t%d%n", type.getName().replace('/', '.'),
                                method.getName() + method.getDesc(), n, line.getInstructionCounter().getCoveredCount(),
                                branches.getCoveredCount(), branches.getTotalCount());
                    }
                }
            }
        }
    }
}
