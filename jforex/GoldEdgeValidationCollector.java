import com.dukascopy.api.*;
import java.time.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.io.*;
import java.util.*;
import java.security.MessageDigest;

@RequiresFullAccess
public class GoldEdgeValidationCollector implements IStrategy {
    private static final Path ROOT=Paths.get("C:/GoldEdge/local/reversal-validation-2022-23");
    private static final long HOUR=3600000L;
    @Configurable("Maximum daily requests per run")
    public int maxRequests=2000;
    @Configurable("Delay between requests (ms)")
    public int delayMs=500;

    private static String digest(byte[] raw) throws Exception {
        byte[] hash=MessageDigest.getInstance("SHA-256").digest(raw);
        StringBuilder s=new StringBuilder();
        for(byte b:hash) s.append(String.format(Locale.ROOT,"%02x",b&255));
        return s.toString();
    }
    private static Path file(String s,LocalDate day,int h) {
        return ROOT.resolve("desktop-exports").resolve(s).resolve(day.toString())
            .resolve(String.format(Locale.ROOT,"%02d.ticks",h));
    }
    private static Path side(Path p) {
        return p.resolveSibling(p.getFileName().toString().replace(".ticks",".sha256"));
    }
    private static boolean verified(Path p) throws Exception {
        Path sha=side(p);
        if(!Files.exists(p)&&!Files.exists(sha)) return false;
        if(!Files.isRegularFile(p)||!Files.isRegularFile(sha)||
           !digest(Files.readAllBytes(p)).equals(new String(Files.readAllBytes(sha),StandardCharsets.US_ASCII).trim()))
            throw new IOException("Incomplete or corrupt export: "+p);
        return true;
    }
    private static void save(Path p,byte[] raw) throws Exception {
        if(verified(p)) return;
        Files.createDirectories(p.getParent());
        Path tmp=Files.createTempFile(p.getParent(),"ticks-",".part");
        Path hash=Files.createTempFile(p.getParent(),"sha-",".part");
        try {
            Files.write(tmp,raw);
            Files.write(hash,(digest(raw)+"\n").getBytes(StandardCharsets.US_ASCII));
            Files.move(tmp,p);
            Files.move(hash,side(p));
        } finally {
            Files.deleteIfExists(tmp);
            Files.deleteIfExists(hash);
        }
    }
    public void onStart(IContext c) throws JFException {
        int requested=0,saved=0,empty=0;
        Path lock=ROOT.resolve("desktop-collector.lock");
        boolean locked=false;
        try {
            if(maxRequests<1||maxRequests>2000||delayMs<500) throw new IOException("Invalid settings");
            Files.createFile(lock); locked=true;
            List<String> rows=Files.readAllLines(ROOT.resolve("desktop-requests.tsv"),StandardCharsets.US_ASCII);
            Instrument fx=Instrument.fromString("EUR/USD");
            Instrument ix=Instrument.fromString("USATECH.IDX/USD");
            if(fx==null||ix==null||!fx.toString().equals("EUR/USD")||!ix.toString().equals("USATECH.IDX/USD"))
                throw new IOException("Instrument mapping differs");
            Set<Instrument> subscriptions=new HashSet<Instrument>(c.getSubscribedInstruments());
            subscriptions.add(fx); subscriptions.add(ix);
            c.setSubscribedInstruments(subscriptions,true);
            for(String line:rows) {
                if(c.isStopped()||requested>=maxRequests) break;
                if(line.trim().isEmpty()) continue;
                String[] x=line.split("\t",-1);
                if(x.length!=4) throw new IOException("Malformed request");
                String s=x[0]; LocalDate day=LocalDate.parse(x[1]);
                int first=Integer.parseInt(x[2]),last=Integer.parseInt(x[3]);
                if(day.getYear()<2022||day.getYear()>2023||day.getDayOfWeek().getValue()>5||
                   !(s.equals("EURUSD")||s.equals("US100"))||first<0||last>24||last<=first||last-first>3)
                    throw new IOException("Request outside validation");
                // Enforce enclosing UTC hours of the frozen local windows.
                ZonedDateTime begin=day.atTime(s.equals("EURUSD")?7:13,s.equals("EURUSD")?0:15)
                    .atZone(ZoneId.of(s.equals("EURUSD")?"Europe/London":"America/New_York"));
                long windowStart=begin.toInstant().toEpochMilli();
                long windowEnd=windowStart+(s.equals("EURUSD")?90:120)*60000L;
                long midnight=day.atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli();
                if(midnight+first*HOUR<(windowStart/HOUR)*HOUR ||
                   midnight+last*HOUR> ((windowEnd+HOUR-1)/HOUR)*HOUR)
                    throw new IOException("Outside frozen session window");
                boolean missing=false;
                for(int h=first;h<last;h++) if(!verified(file(s,day,h))) missing=true;
                if(!missing) continue;
                long start=midnight+first*HOUR,end=midnight+last*HOUR;
                c.getConsole().getOut().println("Request "+(++requested)+"/"+rows.size()+" "+s+" "+day+" UTC "+first+"-"+last);
                List<ITick> ticks=c.getHistory().getTicks(s.equals("EURUSD")?fx:ix,start,end-1);
                ByteArrayOutputStream[] buffers=new ByteArrayOutputStream[last-first];
                DataOutputStream[] streams=new DataOutputStream[last-first];
                for(int k=0;k<buffers.length;k++){buffers[k]=new ByteArrayOutputStream();streams[k]=new DataOutputStream(buffers[k]);}
                long prev=-1; int scale=s.equals("EURUSD")?100000:1000;
                for(ITick t:ticks){
                    long stamp=t.getTime();
                    long bid=Math.round(t.getBid()*scale),ask=Math.round(t.getAsk()*scale);
                    float av=(float)t.getAskVolume(),bv=(float)t.getBidVolume();
                    if(stamp<start||stamp>=end||stamp<prev||!Double.isFinite(t.getBid())||!Double.isFinite(t.getAsk())||
                       bid<=0||ask<bid||ask>0xffffffffL||!Float.isFinite(av)||!Float.isFinite(bv)||av<0||bv<0)
                        throw new IOException("Invalid tick "+s+" "+day);
                    prev=stamp;
                    int k=(int)((stamp-start)/HOUR);
                    DataOutputStream out=streams[k];
                    out.writeInt((int)((stamp-midnight)%HOUR));out.writeInt((int)ask);out.writeInt((int)bid);
                    out.writeFloat(av);out.writeFloat(bv);
                }
                for(int k=0;k<buffers.length;k++){
                    streams[k].close(); byte[] raw=buffers[k].toByteArray(); Path p=file(s,day,first+k);
                    if(verified(p)) continue;
                    if(raw.length==0){empty++;c.getConsole().getOut().println("Unresolved empty "+s+" "+day+" "+(first+k));continue;}
                    save(p,raw);saved++;
                }
                c.getConsole().getOut().println("Saved hours="+saved+" unresolved empty="+empty+" ticks in request="+ticks.size());
                if(!c.isStopped()) Thread.sleep(delayMs);
            }
            c.getConsole().getOut().println("GoldEdge validation collection finished. Requests="+requested+" saved="+saved+" empty="+empty);
        } catch(Exception e){c.getConsole().getErr().println("GoldEdge STOP: "+e);}
        finally{
            if(locked)try{Files.deleteIfExists(lock);}catch(IOException e){c.getConsole().getErr().println(e);}
            c.stop();
        }
    }
    public void onTick(Instrument i,ITick t){}
    public void onBar(Instrument i,com.dukascopy.api.Period p,IBar a,IBar b){}
    public void onMessage(IMessage m){}
    public void onAccount(IAccount a){}
    public void onStop(){}
}
