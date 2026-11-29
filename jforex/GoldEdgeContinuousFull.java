import com.dukascopy.api.*;
import java.time.*;
import java.time.temporal.TemporalAdjusters;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.security.MessageDigest;

@RequiresFullAccess
public class GoldEdgeContinuousFull implements IStrategy {
    private static final Path ROOT = Paths.get("C:/GoldEdge/local/data-cont-002/raw");
    private static final String[] IDS = {"XAUUSD"};
    private static final String[] NAMES = {"XAU/USD"};
    private static final int[] HOURS = {0};

    @Configurable("Maximum new requests per run")
    public int maxRequests = 100;

    @Configurable("Request delay milliseconds (500 minimum)")
    public int requestDelayMs = 500;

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
            if (maxRequests < 1 || maxRequests > 2557) throw new IOException("Invalid request limit");
            if (requestDelayMs < 500 || requestDelayMs > 60000) throw new IOException("Invalid request delay");
            Files.createDirectories(ROOT);
            record(log,"configuration","delay_ms_"+requestDelayMs+"_max_requests_"+maxRequests);
            Map<LocalDate,String> holidayCandidates = new HashMap<LocalDate,String>();
            for (String line : Files.readAllLines(Paths.get("C:/GoldEdge/experiments/xauusd-holiday-candidates.csv"),java.nio.charset.StandardCharsets.UTF_8)) {
                if (line.equals("date,holiday")) continue;
                String[] fields=line.split(",",2);
                if (fields.length!=2 || fields[1].trim().isEmpty()) throw new IOException("Invalid holiday calendar row");
                LocalDate date=LocalDate.parse(fields[0]);
                if (date.getYear()<2015 || date.getYear()>2021 || holidayCandidates.put(date,fields[1])!=null)
                    throw new IOException("Invalid holiday calendar date");
            }
            Instrument[] instruments = new Instrument[IDS.length];
            Set<Instrument> subscriptions = new HashSet<Instrument>(c.getSubscribedInstruments());
            for (int i=0;i<IDS.length;i++) {
                instruments[i] = Instrument.fromString(NAMES[i]);
                if (instruments[i] == null || !NAMES[i].equals(instruments[i].toString()))
                    throw new IOException("Unresolved instrument: "+NAMES[i]);
                subscriptions.add(instruments[i]);
                c.getConsole().getOut().println("GoldEdge mapping: "+IDS[i]+" = "+instruments[i]);
            }
            c.setSubscribedInstruments(subscriptions,true);
            outer:
            for (LocalDate day=LocalDate.of(2015,1,1); day.isBefore(LocalDate.of(2022,1,1)); day=day.plusDays(1)) {
                for (int hour:HOURS) for (int i=0;i<IDS.length;i++) {
                    if (c.isStopped() || requests>=maxRequests) break outer;
                    String key = IDS[i]+"/"+day+"/"+String.format(Locale.ROOT,"%02d",hour);
                    Path file = ROOT.resolve(key+".csv");
                    Path hash = ROOT.resolve(key+".sha256");
                    Path missing = ROOT.resolve(key+".empty");
                    Path approved=ROOT.resolve(key+".reviewed-empty");
                    Path holiday=ROOT.resolve(key+".holiday-empty");
                    if ((Files.exists(missing)?1:0)+(Files.exists(approved)?1:0)+(Files.exists(holiday)?1:0)>1) throw new IOException("Conflicting missing markers: "+key);
                    if (Files.exists(file) || Files.exists(hash)) {
                        if (Files.exists(missing) || Files.exists(approved) || Files.exists(holiday)) throw new IOException("Conflicting empty marker: "+key);
                        if (!Files.exists(file) || !Files.exists(hash) ||
                            !digest(file).equals(new String(Files.readAllBytes(hash),java.nio.charset.StandardCharsets.US_ASCII).trim()))
                            throw new IOException("Incomplete or changed archive: "+key);
                        skipped++;
                        record(log,key,"verified_cache");
                        continue;
                    }
                    if (Files.exists(missing)) {
                        if (day.getDayOfWeek()!=DayOfWeek.SATURDAY && day.getDayOfWeek()!=DayOfWeek.SUNDAY) throw new IOException("Unreviewed weekday empty: "+key);
                        record(log,key,"previous_empty_unverified");
                        empty++;
                        continue;
                    }
                    if (Files.exists(approved)) {
                        if (Files.size(approved)==0) throw new IOException("Empty review evidence: "+key);
                        record(log,key,"reviewed_empty");
                        empty++;
                        continue;
                    }
                    if (Files.exists(holiday)) {
                        if (!holidayCandidates.containsKey(day) || Files.size(holiday)==0) throw new IOException("Invalid holiday evidence: "+key);
                        record(log,key,"previous_holiday_empty_unverified");
                        empty++;
                        continue;
                    }
                    record(log,key,"requested");
                    requests++;
                    long start = day.atTime(hour,0).toInstant(ZoneOffset.UTC).toEpochMilli();
                    List<ITick> ticks = c.getHistory().getTicks(instruments[i],start,start+86399999);
                    if (ticks.isEmpty()) {
                        record(log,key,"empty_unverified");
                        empty++;
                        consecutiveEmpty++;
                        c.getConsole().getOut().println("GoldEdge missing (unverified): "+key);
                        if (consecutiveEmpty>=3) throw new IOException("Three consecutive empty days");
                        if (day.getDayOfWeek()!=DayOfWeek.SATURDAY && day.getDayOfWeek()!=DayOfWeek.SUNDAY) {
                            if (!holidayCandidates.containsKey(day)) throw new IOException("Empty weekday: "+key+"; investigate before resuming");
                            Files.createDirectories(holiday.getParent());
                            Files.write(holiday,(Instant.now()+" "+holidayCandidates.get(day)+"; empty API response; closure unverified\n").getBytes(java.nio.charset.StandardCharsets.UTF_8),StandardOpenOption.CREATE_NEW);
                            record(log,key,"holiday_empty_unverified");
                            c.getConsole().getOut().println("GoldEdge holiday candidate empty: "+key+"; closure unverified");
                            Thread.sleep(requestDelayMs);
                            continue;
                        }
                        Files.createDirectories(missing.getParent());
                        Files.write(missing,(Instant.now()+" empty weekend response; cause unverified\n").getBytes(java.nio.charset.StandardCharsets.US_ASCII),StandardOpenOption.CREATE_NEW);
                        Thread.sleep(requestDelayMs);
                        continue;
                    }
                    consecutiveEmpty = 0;
                    long previous = -1;
                    for (ITick t:ticks) {
                        if (t.getTime()<start || t.getTime()>=start+86400000 || t.getTime()<previous ||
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
                    c.getConsole().getOut().println("GoldEdge saved "+key+" ticks="+ticks.size()+" processed="+(java.time.temporal.ChronoUnit.DAYS.between(LocalDate.of(2015,1,1),day)+1)+"/2557");
                    Thread.sleep(requestDelayMs);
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
