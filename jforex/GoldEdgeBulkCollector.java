import com.dukascopy.api.*;
import java.time.*;
import java.time.temporal.TemporalAdjusters;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.security.MessageDigest;

@RequiresFullAccess
public class GoldEdgeBulkCollector implements IStrategy {
    private static final Path ROOT = Paths.get("C:/GoldEdge/local/jforex-bulk");
    private static final String[] IDS = {"XAUUSD","EURUSD","US500","US100"};
    private static final String[] NAMES = {"XAU/USD","EUR/USD","USA500.IDX/USD","USATECH.IDX/USD"};
    private static final int[] MONTHS = {2,5,8,11};
    private static final int[] HOURS = {2,8,15,19};

    @Configurable("Maximum new requests per run")
    public int maxRequests = 4;

    private static String digest(Path path) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try (InputStream in = Files.newInputStream(path)) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) != -1) md.update(buf,0,n);
        }
        StringBuilder out = new StringBuilder();
        for (byte b : md.digest()) out.append(String.format("%02x", b & 255));
        return out.toString();
    }

    private static void record(Path log, String key, String status) throws IOException {
        Files.write(log, (Instant.now()+","+key+","+status+"\n").getBytes(java.nio.charset.StandardCharsets.UTF_8),
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
    }

    public void onStart(IContext c) throws JFException {
        int requests = 0, saved = 0, skipped = 0, empty = 0, consecutiveEmpty = 0;
        Path log = ROOT.resolve("attempt-"+UUID.randomUUID()+".csv");
        try {
            if (maxRequests < 1 || maxRequests > 448) throw new IOException("Invalid request limit");
            Files.createDirectories(ROOT);
            Instrument[] instruments = new Instrument[4];
            Set<Instrument> subscriptions = new HashSet<Instrument>(c.getSubscribedInstruments());
            for (int i=0;i<4;i++) {
                instruments[i] = Instrument.fromString(NAMES[i]);
                if (instruments[i] == null || !NAMES[i].equals(instruments[i].toString()))
                    throw new IOException("Unresolved instrument: "+NAMES[i]);
                subscriptions.add(instruments[i]);
                c.getConsole().getOut().println("GoldEdge mapping: "+IDS[i]+" = "+instruments[i]);
            }
            c.setSubscribedInstruments(subscriptions,true);
            outer:
            for (int year=2015;year<=2021;year++) for (int month:MONTHS) {
                LocalDate day = LocalDate.of(year,month,1)
                    .with(TemporalAdjusters.dayOfWeekInMonth(2,DayOfWeek.TUESDAY));
                for (int hour:HOURS) for (int i=0;i<4;i++) {
                    if (c.isStopped() || requests>=maxRequests) break outer;
                    String key = IDS[i]+"/"+day+"/"+String.format(Locale.ROOT,"%02d",hour);
                    // Manual UTC export begins at 06:00; API returned empty at 02:00.
                    // Keep this observation missing, never synthesize quotes.
                    if (key.equals("US500/2015-05-12/02")) {
                        record(log,key,"manual_export_indicates_missing");
                        continue;
                    }
                    Path file = ROOT.resolve(key+".csv");
                    Path hash = ROOT.resolve(key+".sha256");
                    Path missing = ROOT.resolve(key+".empty");
                    if (Files.exists(file) || Files.exists(hash)) {
                        if (Files.exists(missing)) throw new IOException("Conflicting empty marker: "+key);
                        if (!Files.exists(file) || !Files.exists(hash) ||
                            !digest(file).equals(new String(Files.readAllBytes(hash),java.nio.charset.StandardCharsets.US_ASCII).trim()))
                            throw new IOException("Incomplete or changed archive: "+key);
                        skipped++;
                        record(log,key,"verified_cache");
                        continue;
                    }
                    if (Files.exists(missing)) {
                        record(log,key,"previous_empty_unverified");
                        empty++;
                        continue;
                    }
                    record(log,key,"requested");
                    requests++;
                    long start = day.atTime(hour,0).toInstant(ZoneOffset.UTC).toEpochMilli();
                    List<ITick> ticks = c.getHistory().getTicks(instruments[i],start,start+3599999);
                    if (ticks.isEmpty()) {
                        record(log,key,"empty_unverified");
                        empty++;
                        consecutiveEmpty++;
                        c.getConsole().getOut().println("GoldEdge missing (unverified): "+key);
                        if (consecutiveEmpty >= 3)
                            throw new IOException("Three consecutive empty responses; investigate provider connectivity before resuming");
                        Files.createDirectories(missing.getParent());
                        Files.write(missing,(Instant.now()+" empty response; cause unknown\n").getBytes(java.nio.charset.StandardCharsets.US_ASCII),StandardOpenOption.CREATE_NEW);
                        Thread.sleep(2000);
                        continue;
                    }
                    consecutiveEmpty = 0;
                    long previous = -1;
                    for (ITick t:ticks) {
                        if (t.getTime()<start || t.getTime()>=start+3600000 || t.getTime()<previous ||
                            !Double.isFinite(t.getBid()) || !Double.isFinite(t.getAsk()) ||
                            t.getBid()<=0 || t.getAsk()<t.getBid())
                            throw new IOException("Invalid tick: "+key);
                        previous=t.getTime();
                    }
                    Files.createDirectories(file.getParent());
                    Path tmp=Files.createTempFile(file.getParent(),"ticks-",".part");
                    try (BufferedWriter w=Files.newBufferedWriter(tmp)) {
                        w.write("timestamp_utc,bid,ask,bid_volume,ask_volume\n");
                        for (ITick t:ticks) w.write(Instant.ofEpochMilli(t.getTime())+","+t.getBid()+","+t.getAsk()+","+t.getBidVolume()+","+t.getAskVolume()+"\n");
                    }
                    String sha=digest(tmp);
                    Files.move(tmp,file);
                    Files.write(hash,(sha+"\n").getBytes(java.nio.charset.StandardCharsets.US_ASCII),StandardOpenOption.CREATE_NEW);
                    saved++;
                    record(log,key,"saved_"+ticks.size()+"_"+sha);
                    c.getConsole().getOut().println("GoldEdge saved "+key+" ticks="+ticks.size());
                    Thread.sleep(2000);
                }
            }
            c.getConsole().getOut().println("GoldEdge batch complete: requests="+requests+" saved="+saved+" cache="+skipped+" empty_unverified="+empty);
        } catch (Exception e) {
            c.getConsole().getErr().println("GoldEdge STOP: "+e.getClass().getSimpleName()+": "+e.getMessage());
        } finally {
            c.stop();
        }
    }
    public void onTick(Instrument i,ITick t) {}
    public void onBar(Instrument i,com.dukascopy.api.Period p,IBar a,IBar b) {}
    public void onMessage(IMessage m) {}
    public void onAccount(IAccount a) {}
    public void onStop() {}
}
