import com.dukascopy.api.Instrument;
import com.dukascopy.api.LoadingProgressListener;
import com.dukascopy.api.system.ITesterClient;
import com.dukascopy.api.system.TesterFactory;
import java.io.Console;
import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintStream;
import java.time.Instant;
import java.util.Arrays;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.concurrent.TimeUnit;
import org.apache.log4j.Level;
import org.apache.log4j.LogManager;
import org.apache.log4j.AppenderSkeleton;
import org.apache.log4j.Logger;
import org.apache.log4j.spi.LoggingEvent;

/** Downloads a bounded discovery sample using the standalone history client. */
public class HistoricalProbe {
    private static final String DEMO = "https://platform.dukascopy.com/demo_3/jforex_3.jnlp";
    private static final Set<String> SYMBOLS = Set.of("EURUSD", "GBPUSD", "USDJPY", "USATECHIDXUSD");
    private static final PrintStream STATUS = System.out;
    private record Request(Set<String> names, long start, long end) {}

    private static Request request(String symbols, String startUtc, String duration) {
        Set<String> names = Set.of(symbols.split(","));
        long start = Instant.parse(startUtc).toEpochMilli();
        long hours = Long.parseLong(duration);
        long end = start + TimeUnit.HOURS.toMillis(hours);
        if (hours < 1 || hours > 24 || names.isEmpty() || !SYMBOLS.containsAll(names)
                || start % 3_600_000L != 0
                || start < Instant.parse("2015-01-01T00:00:00Z").toEpochMilli()
                || end > Instant.parse("2022-01-01T00:00:00Z").toEpochMilli()) {
            throw new IllegalArgumentException("Expected a complete discovery hour");
        }
        return new Request(names, start, end);
    }

    private static void download(ITesterClient client, Request request, int index) throws Exception {
        client.setSubscribedInstruments(request.names().stream().map(Instrument::valueOf).collect(Collectors.toSet()));
        client.setDataInterval(ITesterClient.DataLoadingMethod.ALL_TICKS, request.start(), request.end() - 1);
        long started = System.nanoTime();
        STATUS.printf("HISTORY_REQUEST batch=%d instruments=%s start=%s hours=%d%n", index,
                String.join(",", request.names()), Instant.ofEpochMilli(request.start()),
                TimeUnit.MILLISECONDS.toHours(request.end() - request.start()));
        var future = client.downloadData(new LoadingProgressListener() {
            @Override public void dataLoaded(long from, long to, long current, String information) {
                STATUS.printf("HISTORY_PROGRESS batch=%d elapsed_ms=%d current=%d%n", index,
                        TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - started), current);
            }
            @Override public void loadingFinished(boolean all, long from, long to, long current) {
                STATUS.printf("HISTORY_FINISHED batch=%d complete=%s%n", index, all);
            }
            @Override public boolean stopJob() { return Thread.currentThread().isInterrupted(); }
        });
        try {
            future.get(180, TimeUnit.SECONDS);
        } finally {
            if (!future.isDone()) future.cancel(true);
        }
        STATUS.printf("HISTORY_RETURNED batch=%d elapsed_ms=%d%n", index,
                TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - started));
    }

    private static void enableSafeDiagnostics() {
        LogManager.resetConfiguration();
        Logger root = Logger.getRootLogger();
        root.setLevel(Level.WARN);
        root.addAppender(new AppenderSkeleton() {
            @Override protected void append(LoggingEvent event) {
                // Emit fixed categories only. SDK messages can include login request details.
                String message = event.getRenderedMessage();
                if (message == null) return;
                String lower = message.toLowerCase(java.util.Locale.ROOT);
                if (lower.contains("too many requests") || lower.matches("(?s).*\\b429\\b.*")) {
                    STATUS.println("SDK_WARNING category=possible_http_429");
                } else if (lower.contains("timed out") || lower.contains("timeout")) {
                    STATUS.println("SDK_WARNING category=timeout");
                } else if (lower.contains("connection reset") || lower.contains("connection refused")) {
                    STATUS.println("SDK_WARNING category=connection_failure");
                }
            }
            @Override public void close() { }
            @Override public boolean requiresLayout() { return false; }
        });
    }

    public static void main(String[] args) {
        int exitCode = 1;
        ITesterClient client = null;
        String phase = "arguments";
        try {
            boolean pipe = args.length == 2 && args[1].equals("--pipe");
            if (!pipe && (args.length < 4 || (args.length - 1) % 3 != 0)) {
                throw new IllegalArgumentException("Expected cache then repeated instrument/start/hours triplets");
            }
            var requests = new java.util.ArrayList<Request>();
            for (int i = 1; !pipe && i < args.length; i += 3) {
                requests.add(request(args[i], args[i + 1], args[i + 2]));
            }
            phase = "credentials";
            BufferedReader input = pipe ? new BufferedReader(new InputStreamReader(System.in)) : null;
            Console console = System.console();
            if (!pipe && console == null) throw new IllegalStateException("A private credential input is required");
            char[] login = pipe ? input.readLine().toCharArray() : console.readPassword("Demo login (hidden): ");
            char[] password = pipe ? input.readLine().toCharArray() : console.readPassword("Demo password (hidden): ");
            System.setOut(new PrintStream(OutputStream.nullOutputStream()));
            System.setErr(new PrintStream(OutputStream.nullOutputStream()));
            enableSafeDiagnostics();
            phase = "instantiate";
            client = TesterFactory.getDefaultInstance();
            client.setCacheDirectory(new File(args[0]));
            phase = "connect";
            long t = System.nanoTime();
            STATUS.println("CONNECTING");
            try {
                client.connect(DEMO, new String(login), new String(password));
            } finally {
                Arrays.fill(login, '\0');
                Arrays.fill(password, '\0');
            }
            for (int attempt = 0; attempt < 50 && !client.isConnected(); attempt++) {
                Thread.sleep(500);
            }
            if (!client.isConnected()) {
                throw new java.util.concurrent.TimeoutException();
            }
            STATUS.printf("CONNECTED elapsed_ms=%d%n", TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - t));
            phase = "history";
            if (pipe) {
                String line;
                int batch = 0;
                while ((line = input.readLine()) != null) {
                    String[] fields = line.split("\\s+");
                    download(client, request(fields[0], fields[1], fields[2]), ++batch);
                }
            } else {
                for (int i = 0; i < requests.size(); i++) download(client, requests.get(i), i + 1);
            }
            exitCode = 0;
        } catch (Throwable failure) {
            STATUS.printf("FAILED phase=%s%n", phase);
            for (Throwable cause = failure; cause != null; cause = cause.getCause()) {
                StackTraceElement[] frames = cause.getStackTrace();
                String origin = frames.length > 0
                        ? frames[0].getClassName() + "." + frames[0].getMethodName() : "unknown";
                STATUS.printf("ERROR type=%s origin=%s%n", cause.getClass().getName(), origin);
            }
        } finally {
            if (client != null) {
                try { client.disconnect(); } catch (RuntimeException ignored) { }
            }
        }
        System.exit(exitCode);
    }
}
