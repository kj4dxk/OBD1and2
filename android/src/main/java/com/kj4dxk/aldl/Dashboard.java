package com.kj4dxk.aldl;

import android.app.*;
import android.content.*;
import android.hardware.usb.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.widget.Toast;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;
import com.hoho.android.usbserial.driver.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;

public final class Dashboard extends Activity {
    private static final String PERMISSION = "com.kj4dxk.aldl.USB";
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final ScheduledExecutorService storageWorker = Executors.newSingleThreadScheduledExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private volatile int generation;
    private UsbManager manager;
    private UsbSerialPort pending;
    private UsbDevice selectedDevice;
    private final Runnable checkCable = new Runnable() {
        @Override public void run() {
            if (selectedDevice == null) return;
            UsbDevice seen = manager.getDeviceList().get(selectedDevice.getDeviceName());
            if (!selectedDevice.equals(seen)) disconnect("USB unplugged • logging stopped");
            else ui.postDelayed(this, 1000);
        }
    };
    private PyObject core;
    private Cluster screen;
    private File logs, exporting;
    private volatile LogStore logStore;
    private boolean windowsExport, aldlBundleExport;
    private boolean ready, replaying, obd;
    private volatile boolean active;
    private final Object replayLock=new Object();
    volatile boolean replayAvailable;
    volatile String replayState="stopped";
    private Uri replayUri;
    private File replayFile;
    private AppUpdates updates;
    boolean busyRecording(){return active || pending!=null || replaying;}
    void updateApp(){updates.check();}
    void refreshAbout(){updates.about(update->screen.aboutUpdate=update,people->screen.aboutContributors=people);}
    void openContributors(){
        try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://github.com/kj4dxk/OBD1and2/graphs/contributors")));}
        catch(RuntimeException e){toast("Could not open the GitHub contributors page");}
    }
    private int analysisGeneration;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        updates=new AppUpdates(this);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        screen = new Cluster(this);
        setContentView(screen);
        manager = (UsbManager)getSystemService(USB_SERVICE);
        IntentFilter filter = new IntentFilter(PERMISSION);
        filter.addAction(UsbManager.ACTION_USB_DEVICE_DETACHED);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(permission, filter, RECEIVER_NOT_EXPORTED);
        else registerReceiver(permission, filter);
        try {
            logStore = new LogStore(this,getSharedPreferences("log-location",MODE_PRIVATE).getString("tree",""));
            logs = logStore.folder;
        } catch (IOException e) {
            screen.status="Cannot prepare log destination: "+e.getMessage();
        }
        worker.execute(() -> {
            try {
                if (logStore==null) throw new IOException("Choose a log destination in Config");
                logStore.sync();
                if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
                core = Python.getInstance().getModule("mobile");
                String saved = core.callAttr("startup", logs.getAbsolutePath()).toString();
                boolean example = new JSONObject(saved).optBoolean("example");
                ui.post(() -> {
                    ready = true;
                    screen.status = example ? "G2500 example / waiting for input" : "Restored history / waiting for input";
                    show(saved, example ? "SAMPLE" : "SAVED");
                });
            } catch (RuntimeException | JSONException | IOException e) {
                ui.post(() -> {
                    ready = false;
                    screen.status = "Could not open log destination: "+e.getMessage();
                    screen.invalidate();
                });
            }
        });
        storageWorker.scheduleWithFixedDelay(()->{
            if(active) syncLogs(false);
        },15,15,TimeUnit.SECONDS);
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION |
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    private void show(String json, String source) {
        try {
            JSONObject next=new JSONObject(json);
            if(!next.optString("stream").equals(screen.values.optString("stream")))screen.resetPaging();
            screen.values = next;
            screen.source = source;
            screen.last = SystemClock.elapsedRealtime();
            screen.invalidate();
        } catch (JSONException e) { screen.status = "Invalid data"; }
    }

    private void disconnect(String reason) {
        generation++;
        synchronized(replayLock){
            replayAvailable=false;replayState="stopped";replayLock.notifyAll();
        }
        selectedDevice = null;
        ui.removeCallbacks(checkCable);
        pending = null;
        active = false;
        replaying = false;
        if (screen.source.equals("REPLAY")) screen.source = "SAVED";
        if ("LIVE".equals(screen.source) || "STALE".equals(screen.source))
            screen.source = "OFFLINE";
        screen.invalidate();
        screen.status = reason;
    }

    void playReplay(){
        if(!replayAvailable)return;
        if(replayState.equals("stopped")){replay(replayUri,replayFile);return;}
        synchronized(replayLock){
            replayState="playing";replayLock.notifyAll();
        }
        screen.status="Replay playing";screen.invalidate();
    }
    void pauseReplay(){
        synchronized(replayLock){
            if(!replayAvailable || !replayState.equals("playing"))return;
            replayState="paused";replayLock.notifyAll();
        }
        screen.status="Replay paused";screen.invalidate();
    }
    void stopReplay(){
        if(!replayAvailable)return;
        disconnect("Replay stopped");
        synchronized(replayLock){replayAvailable=true;replayState="stopped";}
        screen.invalidate();
    }
    private boolean awaitReplay(int id,int delay) throws InterruptedException {
        synchronized(replayLock){
            long remaining=Math.max(0,delay);
            while(id==generation){
                if(replayState.equals("paused")){replayLock.wait();continue;}
                if(!replayState.equals("playing"))return false;
                if(remaining<=0)return true;
                long start=SystemClock.elapsedRealtime();
                replayLock.wait(remaining);
                remaining-=SystemClock.elapsedRealtime()-start;
            }
            return false;
        }
    }

    @Override protected void onDestroy() {
        updates.close();
        disconnect("Closed");
        unregisterReceiver(permission);
        worker.shutdown();
        storageWorker.shutdown();
        ui.removeCallbacksAndMessages(null);
        super.onDestroy();
    }

    private boolean syncLogs(boolean importFiles) {
        LogStore store=logStore;
        if(store==null)return false;
        try { store.sync(importFiles); return true; }
        catch(IOException | RuntimeException e) {
            ui.post(()->{screen.status="Log folder sync failed: "+e.getMessage();screen.invalidate();});
            return false;
        }
    }

    void chooseLogDestination() {
        if(busyRecording()) { toast("Disconnect or finish replay before changing the log folder"); return; }
        String current=getSharedPreferences("log-location",MODE_PRIVATE).getString("tree","");
        new AlertDialog.Builder(this).setTitle("Log destination")
            .setMessage((current.isEmpty()?"App private storage":Uri.parse(current).getLastPathSegment())+
                "\nLogs remain in their original folder when you change destinations.")
            .setItems(new String[]{"Choose a folder","Use app private storage"},(d,i)->{
                if(i==0) {
                    Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION |
                                  Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION | Intent.FLAG_GRANT_PREFIX_URI_PERMISSION);
                    startActivityForResult(pick,42);
                } else setLogDestination("");
            }).setNegativeButton("Cancel",null).show();
    }

    private void setLogDestination(String tree) {
        if(busyRecording()) { toast("Disconnect before changing the log folder"); return; }
        ready=false;
        worker.execute(()->{
            try {
                if(logStore!=null) {
                    try { logStore.sync(); }
                    catch(IOException e) { toast("Previous log working copies were kept: "+e.getMessage()); }
                }
                LogStore next=new LogStore(this,tree);
                next.sync();
                getSharedPreferences("log-location",MODE_PRIVATE).edit().putString("tree",tree).commit();
                logStore=next;logs=next.folder;
                if(!Python.isStarted())Python.start(new AndroidPlatform(getApplicationContext()));
                core=Python.getInstance().getModule("mobile");
                ui.post(()->{ready=true;screen.status="Log destination saved";screen.invalidate();toast("Log destination saved");});
            } catch(Exception e) {
                ui.post(()->{ready=core!=null;screen.status="Could not change log folder: "+e.getMessage();screen.invalidate();});
            }
        });
    }

    private final BroadcastReceiver permission = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) {
            if (UsbManager.ACTION_USB_DEVICE_DETACHED.equals(intent.getAction())) {
                UsbDevice removed = intent.getParcelableExtra(UsbManager.EXTRA_DEVICE);
                if (removed != null && removed.equals(selectedDevice))
                    disconnect("USB unplugged • logging stopped");
                return;
            }
            UsbSerialPort port = pending;
            if (port == null || intent.getIntExtra("request", -1) != generation) return;
            pending = null;
            if (manager.hasPermission(port.getDriver().getDevice())) connect(port);
            else disconnect("USB permission denied");
        }
    };

    void choose() {
        if (!ready) return;
        ArrayList<String> choices = new ArrayList<>();
        ArrayList<UsbSerialPort> ports = new ArrayList<>();
        if (manager != null) {
            for (UsbSerialDriver d : UsbSerialProber.getDefaultProber().findAllDrivers(manager)) {
                for (UsbSerialPort port : d.getPorts()) {
                    UsbDevice dev = d.getDevice();
                    choices.add(String.format(Locale.US, "%s  %04X:%04X  •  device %d / port %d",
                        d.getClass().getSimpleName().replace("SerialDriver",""), dev.getVendorId(),
                        dev.getProductId(), dev.getDeviceId(), port.getPortNumber() + 1));
                    ports.add(port);
                }
            }
        }
        choices.add("Open a saved log");
        choices.add("Log library");
        if (active || pending != null || replaying) choices.add(replaying ? "Stop replay" : "Disconnect USB");
        new AlertDialog.Builder(this).setTitle(ports.isEmpty() ? "No USB serial adapter detected" :
            "Choose USB port · ALDL rate Auto")
            .setItems(choices.toArray(new String[0]), (dialog, i) -> {
                if (i < ports.size()) {
                    UsbSerialPort selected = ports.get(i);
                    new AlertDialog.Builder(this).setTitle("Which cable is on this port?")
                            .setItems(new String[]{"ALDL sampling cable / receive only",
                                    "OBDLink USB / OBD-II queries at 115200 baud"},
                                    (pick,mode)->requestPort(selected,mode==1)).show();
                    return;
                }
                switch (i - ports.size()) {
                    case 0: openExternal(); break;
                    case 1: logsMenu(); break;
                    default: disconnect("Disconnected");
                }
            }).show();
    }

    public final class Adapter {
        private final UsbSerialPort port;
        private final int id;
        Adapter(UsbSerialPort port, int id){this.port=port;this.id=id;}

        public String exchange(String command,int timeout) throws IOException {
            if(id!=generation)throw new IOException("Stopped");
            if(!command.matches("ATI|ATE0|ATL0|ATS1|ATH1|ATSP0|STI|STDI|STSN|01[0-9A-F]{2}|03|07|0A"))
                throw new IOException("Unsupported request");
            port.write((command+"\r").getBytes(java.nio.charset.StandardCharsets.US_ASCII),1000);
            long end=SystemClock.elapsedRealtime()+timeout;
            byte[] buf=new byte[1024];
            StringBuilder reply=new StringBuilder();
            while(id==generation && SystemClock.elapsedRealtime()<end && reply.length()<131072){
                int n=port.read(buf,200);
                for(int j=0;j<n;j++){
                    if(buf[j]=='>')return reply.toString();
                    reply.append((char)(buf[j]&255));
                }
            }
            throw new IOException("No adapter prompt");
        }
    }

    private void requestPort(UsbSerialPort port, boolean useObd) {
        disconnect("Waiting for permission");
        obd=useObd;
        UsbDevice dev=port.getDriver().getDevice();
        selectedDevice = dev;
        ui.postDelayed(checkCable, 1000);
        if(manager.hasPermission(dev))connect(port);
        else {
            pending=port;
            Intent reply=new Intent(PERMISSION).setPackage(getPackageName()).putExtra("request",generation);
            manager.requestPermission(dev,PendingIntent.getBroadcast(this,generation,reply,
                    PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
        }
    }

    private void connect(UsbSerialPort port) {
        int id = ++generation;
        final boolean useObd=obd;
        int rate = useObd?115200:4800;
        active = true;
        screen.status = useObd?"Looking for an OBDLink response":"Waiting for ALDL · Auto baud";
        screen.counters = new JSONObject();
        // Keep the previous readings and their source label until a valid live frame arrives.
        worker.execute(() -> {
            UsbDeviceConnection connection = null;
            try {
                UsbDevice dev = port.getDriver().getDevice();
                if (id != generation) return;
                connection = manager.openDevice(dev);
                if (connection == null) throw new IOException("Unavailable");
                port.open(connection);
                port.setParameters(rate, 8, UsbSerialPort.STOPBITS_1, UsbSerialPort.PARITY_NONE);
                if(useObd){
                    PyObject scanner=Python.getInstance().getModule("obd_mobile").callAttr("Scan",
                            new Adapter(port,id), logs.getAbsolutePath());
                    while(id==generation){
                        String packet=scanner.callAttr("poll").toString();
                        ui.post(()->{
                            if(id!=generation)return;
                            show(packet,"LIVE");
                            screen.status="OBDLink USB / 115200 baud";
                        });
                        SystemClock.sleep(120);
                    }
                    return;
                }
                port.setDTR(true);
                port.setRTS(true);
                PyObject session = core.callAttr("Session", logs.getAbsolutePath());
                int aldlRate=4800;
                long rateStarted=SystemClock.elapsedRealtime();
                boolean rateLocked=false;
                byte[] buf = new byte[4096];
                while (generation == id) {
                    int n = port.read(buf, 250);
                    if (id != generation) break;
                    long now=SystemClock.elapsedRealtime();
                    if(!rateLocked && now-rateStarted>=8000){
                        aldlRate=aldlRate==4800?2400:4800;
                        port.setParameters(aldlRate,8,UsbSerialPort.STOPBITS_1,UsbSerialPort.PARITY_NONE);
                        session=core.callAttr("Session",logs.getAbsolutePath());
                        rateStarted=now;
                    }
                    if (n <= 0) continue;
                    long stamp = SystemClock.elapsedRealtime();
                    String result = session.callAttr("feed", (Object)Arrays.copyOf(buf, n),
                            stamp / 1000.0).toString();
                    if(result.contains("\"rpm\""))rateLocked=true;
                    final int detectedRate=aldlRate;
                    ui.post(() -> {
                        if (id != generation) return;
                        try {
                            screen.counters = new JSONObject(result);
                            if (screen.counters.has("rpm")) {
                                show(result, "LIVE");
                                screen.last = stamp;
                                screen.status = "USB · Auto detected " + detectedRate + " baud";
                            }
                        } catch (JSONException e) { disconnect("Decode error"); }
                    });
                }
            } catch (Exception e) {
                ui.post(() -> {
                    if (id == generation) disconnect(useObd?"OBD-II stopped. Check port, ignition and adapter.":"USB stopped • choose cable to retry");
                });
            } finally {
                try { port.close(); } catch (Exception ignored) {}
                if (connection != null) connection.close();
                syncLogs(false);
            }
        });
    }

    void spec() {
        if(screen.isObd()){
            new AlertDialog.Builder(this).setTitle("OBD-II / OBDLink USB").setMessage(
                    "115200 baud. Supported Mode 01 readings and readiness monitors. DTC services 03 (stored), 07 (pending), 0A (permanent) refresh every 15 seconds. Unanswered services are listed. No code clearing.")
                    .setPositiveButton("Close",null).show();
            return;
        }
        new AlertDialog.Builder(this).setTitle("GM ALDL 160 / Receive only")
                .setMessage("A058    1991 C1500    20 bytes    1227747\nA179    1992 G2500    23 bytes    16146299\n\nAutomatic selection requires three matching frames and PROM IDs. A stream match does not confirm the installed ECM.\n\nDTCs show the latest frame and earlier observations. Reserved bits are excluded. No code-clearing commands are sent.")
                .setPositiveButton("Close", null).show();
    }

    private void refreshLibrary(){
        String selected=screen.logSelection>=0 && screen.logSelection<screen.logNames.length
                ?screen.logNames[screen.logSelection]:"";
        File[] files=logs.listFiles(f->f.isFile() && (f.getName().endsWith("_LOG.txt")
                || f.getName().equals("startup-history.txt") || f.getName().endsWith("_OBD2.jsonl")
                || f.getName().endsWith("_LOG.jsonl") || f.getName().endsWith(".aldl")));
        if(files==null)files=new File[0];
        Arrays.sort(files,Comparator.comparingLong(File::lastModified).reversed());
        screen.logNames=new String[files.length];screen.logSelection=files.length==0?-1:0;
        for(int i=0;i<files.length;i++){
            screen.logNames[i]=files[i].getName();
            if(selected.equals(screen.logNames[i]))screen.logSelection=i;
        }
    }

    void logsMenu(){
        if(!ready)return;
        refreshLibrary();screen.page=7;screen.resetPaging();screen.invalidate();
        storageWorker.execute(()->{
            if(syncLogs(!active))ui.post(()->{
                if(screen.page==7){refreshLibrary();screen.invalidate();}
            });
        });
    }
    private File selectedLog(){
        int i=screen.logSelection;
        return i>=0 && i<screen.logNames.length?new File(logs,screen.logNames[i]):null;
    }
    void openExternal(){
        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),1);
    }
    void replaySelected(){File f=selectedLog();if(f!=null)replay(null,f);else toast("Select a recording first");}
    void exportSelected(){File f=selectedLog();if(f!=null)exportFile(f);else toast("Select a recording first");}
    void logOptions(){
        new AlertDialog.Builder(this).setTitle("Log options").setItems(
                new String[]{"Road reports and bookmarks","Use WinALDL log at startup","Refresh list"},(d,i)->{
                    if(i==0)roadMenu();
                    else if(i==1)startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                            .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),3);
                    else logsMenu();
                }).show();
    }
    void advisor(){
        if(!ready)return;
        refreshLibrary();
        if(screen.logNames.length>0)screen.logSelection=0;
        File f=selectedLog();
        if(f==null){screen.page=8;screen.advisorName="";screen.advisorPrompt="";
            screen.advisorReport="No recordings yet. Record a log or choose one from Logs.";
            screen.advisorPage=0;screen.invalidate();return;}
        analyze(f);
    }
    void advisorSelected(){File f=selectedLog();if(f!=null)analyze(f);else advisor();}
    void copyAdvisor(){
        if(screen.advisorPrompt.isEmpty()){toast("Analyze a log first");return;}
        getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Log analysis",screen.advisorPrompt));
        toast("Prompt copied");
    }
    void googleAdvisor(){if(!screen.advisorPrompt.isEmpty())google(screen.advisorPrompt);else toast("Analyze a log first");}

    private void analyze(File file) {
        int id=++analysisGeneration;
        screen.page=8;screen.advisorName=file.getName();screen.advisorPrompt="";
        screen.advisorReport="Analyzing on this device…";screen.advisorPage=0;screen.invalidate();
        new Thread(() -> {
            try {
                String method=file.getName().endsWith(".jsonl")?"advisor":"advisor";
                JSONObject result = new JSONObject((file.getName().endsWith(".jsonl")
                        ? Python.getInstance().getModule("obd_mobile").callAttr(method,file.getPath())
                        : core.callAttr(method,file.getPath())).toString());
                String report = result.getString("report"), prompt = result.getString("prompt");
                ui.post(() -> {
                    if (isDestroyed() || isFinishing() || id!=analysisGeneration) return;
                    screen.advisorReport=report+"\n\nGoogle AI Mode opens with the prompt. Attach the selected log in the AI page if needed.";
                    screen.advisorPrompt=prompt;screen.invalidate();
                });
            } catch (Exception e) {
                ui.post(()->{if(id==analysisGeneration){screen.advisorReport="Could not analyze this recording. Choose a complete ALDL or OBD-II log.";screen.invalidate();}});
            }
        },"Offline ALDL Advisor").start();
    }

    private void google(String prompt) {
        Uri url = Uri.parse("https://www.google.com/search").buildUpon()
                .appendQueryParameter("udm","50").appendQueryParameter("q",prompt).build();
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, url).addCategory(Intent.CATEGORY_BROWSABLE));
        } catch (ActivityNotFoundException | SecurityException e) {
            toast("No browser available. Use Copy prompt instead.");
        }
    }

    void roadMenu() {
        if (!ready) return;
        String[] actions = {"Mark live event", "Road report", "Compare two logs", "Set baseline"};
        new AlertDialog.Builder(this).setTitle("1991 C1500 / A058").setItems(actions, (d, action) -> {
            if (action == 0) {
                String[] events = core.get("EVENTS").toJava(String[].class);
                new AlertDialog.Builder(this).setTitle("Bookmark").setItems(events, (dialog, i) -> {
                    JSONObject frame = screen.values;
                    if (!active || !"LIVE".equals(screen.source) || !"A058".equals(frame.optString("stream"))
                            || !frame.has("seconds") || SystemClock.elapsedRealtime()-screen.last>5000) {
                        toast("Wait for a live A058 recording"); return;
                    }
                    try {
                        toast(core.callAttr("mark", new File(logs, frame.getString("log")).getPath(),
                                events[i], frame.getDouble("seconds")).toString());
                    } catch (Exception e) { toast(e.getMessage()); }
                }).show();
                return;
            }
            String[] names = logs.list((dir, n) -> n.endsWith("_LOG.txt"));
            if (names == null || names.length == 0) { toast("No recordings yet"); return; }
            Arrays.sort(names, Collections.reverseOrder());
            new AlertDialog.Builder(this).setTitle("Choose A058 recording").setItems(names, (dialog, i) -> {
                if (action == 2) {
                    new AlertDialog.Builder(this).setTitle("Earlier reference log").setItems(names,
                            (ref, j) -> roadReport(names[i], names[j], false)).show();
                } else if (action == 3) {
                    new AlertDialog.Builder(this).setMessage("Replace the baseline with " + names[i] + "?")
                            .setPositiveButton("Save", (confirm, j) -> roadReport(names[i], null, true))
                            .setNegativeButton("Cancel", null).show();
                } else roadReport(names[i], null, false);
            }).show();
        }).show();
    }

    private void roadReport(String name, String reference, boolean save) {
        // The serial executor stays dedicated to USB reads while connected.
        new Thread(() -> {
            try {
                String text = core.callAttr("report", new File(logs, name).getPath(),
                        reference == null ? null : new File(logs, reference).getPath(), save).toString();
                ui.post(() -> {
                    if (!isDestroyed() && !isFinishing())
                        new AlertDialog.Builder(this).setTitle("A058 road test").setMessage(text)
                                .setPositiveButton("Close", null).show();
                });
            } catch (Exception e) { toast(e.getMessage()); }
        }, "A058 report").start();
    }

    private void exportLog() {
        String[] names = logs.list((d, n) -> n.endsWith("_LOG.txt") || n.endsWith(".marks.jsonl") || n.endsWith("_OBD2.jsonl") || n.endsWith("_LOG.jsonl"));
        if (names == null || names.length == 0) {
            Toast.makeText(this, "No live logs yet", Toast.LENGTH_SHORT).show();
            return;
        }
        Arrays.sort(names, Collections.reverseOrder());
        new AlertDialog.Builder(this).setTitle("Export log").setItems(names, (d, i) -> {
            exportFile(new File(logs,names[i]));
        }).show();
    }

    private void exportFile(File file){
            exporting=file;
            String name=file.getName();
            if (name.endsWith("_OBD2.jsonl")) {
                new AlertDialog.Builder(this).setTitle("OBD-II export format")
                        .setItems(new String[]{"Windows OBD1and2", "Original Android snapshots"},
                                (dialog, format) -> saveAs(format == 0)).show();
            } else if(name.endsWith(".txt")) {
                new AlertDialog.Builder(this).setTitle("ALDL export format")
                        .setItems(new String[]{"Portable ALDL with metadata", "WinALDL text"},
                                (dialog,format)->saveAs(false,format==0)).show();
            } else saveAs(false);
    }

    private void saveAs(boolean windows) {
        saveAs(windows,false);
    }

    private void saveAs(boolean windows, boolean bundle) {
        windowsExport = windows;
        aldlBundleExport = bundle;
        String name = exporting.getName();
        if (windows) name = "OBD2_" + name.replace("_OBD2.jsonl","_LOG.jsonl");
        if (bundle) name = name.replaceFirst("\\.txt$", ".aldl");
        startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(
                name.endsWith(".jsonl") || name.endsWith(".aldl") || bundle ? "application/octet-stream" : "text/plain")
                .putExtra(Intent.EXTRA_TITLE, name), 2);
    }

    @Override protected void onActivityResult(int request, int code, Intent result) {
        super.onActivityResult(request, code, result);
        if(request==71){
            if(getPackageManager().canRequestPackageInstalls())updates.install();
            else toast("Installation permission was not granted");
            return;
        }
        if (code != RESULT_OK || result == null || result.getData() == null) return;
        Uri uri = result.getData();
        if(request==42){
            try {
                int flags=result.getFlags() & (Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
                if(flags!=(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION))
                    throw new SecurityException("Folder needs read and write access");
                getContentResolver().takePersistableUriPermission(uri,flags);
                setLogDestination(uri.toString());
            } catch(SecurityException e) { toast("Could not keep access to this folder"); }
            return;
        }
        if (request == 2 && exporting != null) {
            File file = exporting;
            boolean windows = windowsExport;
            boolean bundle = aldlBundleExport;
            new Thread(() -> {
                File tmp = null;
                try {
                    if (windows || bundle) {
                        tmp = File.createTempFile("desktop", ".jsonl", getCacheDir());
                        if(windows) Python.getInstance().getModule("obd_mobile").callAttr(
                                "windows_export", file.getPath(), tmp.getPath());
                        else core.callAttr("export_aldl",file.getPath(),tmp.getPath());
                    }
                    try (InputStream in = new FileInputStream(windows || bundle ? tmp : file);
                         OutputStream out = getContentResolver().openOutputStream(uri)) {
                        copy(in, out);
                    }
                    toast("Log exported");
                } catch (Exception e) { toast("Export failed"); }
                finally { if (tmp != null) tmp.delete(); }
            }).start();
        } else if (request == 1) replay(uri,null);
        else if (request == 3) {
            disconnect("Loading history");
            int id=generation;
            worker.execute(() -> {
                File tmp=new File(getCacheDir(),"startup.txt");
                try {
                    try(InputStream in=getContentResolver().openInputStream(uri);
                        OutputStream out=new FileOutputStream(tmp)){copy(in,out);}
                    if(id!=generation)return;
                    String saved=core.callAttr("install_history",logs.getAbsolutePath(),tmp.getPath()).toString();
                    syncLogs(false);
                    ui.post(()->{
                        if(id!=generation)return;
                        screen.counters=new JSONObject();
                        show(saved,"SAVED");
                        screen.status="Imported history / waiting for input";
                        toast("Saved for startup");
                    });
                } catch(Exception e){
                    ui.post(()->{if(id==generation){
                        screen.status="Could not import history";
                        toast("Choose a valid A058 or A179 WinALDL log");
                    }});
                } finally {tmp.delete();}
            });
        }
    }

    private void replay(Uri uri, File local) {
            disconnect("Opening log");
            replaying = true;
            synchronized(replayLock){
                replayUri=uri;replayFile=local;replayAvailable=true;replayState="playing";
            }
            screen.showGauges();
            screen.counters = new JSONObject();
            int id = generation;
            worker.execute(() -> {
                File tmp = new File(getCacheDir(), local==null?"import.txt":local.getName());
                try {
                    try (InputStream in = local==null ? getContentResolver().openInputStream(uri) : new FileInputStream(local);
                         OutputStream out = new FileOutputStream(tmp)) { copy(in, out); }
                    PyObject replay = core.callAttr("Replay", tmp.getAbsolutePath());
                    boolean seen = false;
                    try {
                        while (generation == id) {
                            String json = replay.callAttr("advance").toString();
                            if (json.isEmpty()) break;
                            seen = true;
                            JSONObject row = new JSONObject(json);
                            int delay = row.getInt("delay");
                            if(!awaitReplay(id,delay))break;
                            ui.post(new Runnable(){
                                @Override public void run(){
                                    if(generation!=id)return;
                                    if(replayState.equals("paused")){ui.postDelayed(this,80);return;}
                                    show(json,"REPLAY");
                                    screen.status="Replay • "+row.optString("elapsed")+" s";
                                }
                            });
                        }
                    } finally { replay.callAttr("close"); }
                    if(!awaitReplay(id,0))return;
                    if (!seen) throw new IOException("Empty log");
                    ui.post(() -> {
                        if(id==generation){
                            replaying=false;replayState="stopped";
                            screen.status="Replay complete";screen.invalidate();
                        }
                    });
                } catch (Exception e) {
                    ui.post(() -> { if (id == generation) disconnect("Cannot read this WinALDL log"); });
                } finally { tmp.delete(); }
            });
    }

    private void toast(String message) {
        ui.post(() -> Toast.makeText(this, message, Toast.LENGTH_SHORT).show());
    }

    private static void copy(InputStream in, OutputStream out) throws IOException {
        byte[] buffer = new byte[16384];
        for (int n; (n = in.read(buffer)) != -1;) out.write(buffer, 0, n);
    }
}
