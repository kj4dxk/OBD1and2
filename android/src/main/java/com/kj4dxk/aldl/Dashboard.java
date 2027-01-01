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
    private boolean windowsExport, aldlBundleExport;
    private boolean ready, active, replaying, obd;
    private AppUpdates updates;
    boolean busyRecording(){return active || pending!=null || replaying;}
    void updateApp(){updates.check();}
    void refreshAbout(){updates.about(update->screen.aboutUpdate=update,people->screen.aboutContributors=people);}
    void openContributors(){
        try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://github.com/kj4dxk/OBD1and2/graphs/contributors")));}
        catch(RuntimeException e){toast("Could not open the GitHub contributors page");}
    }
    private int baud = 4800;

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
        logs = new File(getFilesDir(), "logs");
        logs.mkdirs();
        worker.execute(() -> {
            try {
                if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
                core = Python.getInstance().getModule("mobile");
                String saved = core.callAttr("startup", logs.getAbsolutePath()).toString();
                boolean example = new JSONObject(saved).optBoolean("example");
                ui.post(() -> {
                    ready = true;
                    screen.status = example ? "G2500 example / waiting for input" : "Restored history / waiting for input";
                    show(saved, example ? "SAMPLE" : "SAVED");
                });
            } catch (RuntimeException | JSONException e) {
                ui.post(() -> {
                    ready = core != null;
                    screen.status = ready ? "Could not restore last log" : "Decoder unavailable";
                });
            }
        });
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

    @Override protected void onDestroy() {
        updates.close();
        disconnect("Closed");
        unregisterReceiver(permission);
        worker.shutdown();
        ui.removeCallbacksAndMessages(null);
        super.onDestroy();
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
        choices.add("Sample • 1992 G2500  /  A179");
        choices.add("Sample • 1991 C1500  /  A058");
        choices.add("Replay WinALDL log");
        choices.add("Export a recorded log");
        choices.add("Sampling rate • " + baud + " baud");
        choices.add("1991 C1500 / Road reports and bookmarks");
        choices.add("Sample / OBD-II with DTCs");
        if (active || pending != null || replaying) choices.add(replaying ? "Stop replay" : "Disconnect USB");
        new AlertDialog.Builder(this).setTitle(ports.isEmpty() ? "No USB serial adapter detected" :
            "Choose USB port / ALDL rate • " + baud + " baud")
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
                    case 0: case 1:
                        disconnect("Simulated readings • logging off");
                        show(core.callAttr("sample", i == ports.size() ? 23 : 20).toString(), "SAMPLE");
                        screen.page = 0;screen.invalidate();
                        break;
                    case 2:
                        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                                .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), 1);
                        break;
                    case 3: exportLog(); break;
                    case 4:
                        disconnect("Select the cable to connect");
                        baud = baud == 4800 ? 2400 : 4800;
                        choose();
                        break;
                    case 5: roadMenu(); break;
                    case 6:
                        disconnect("Simulated OBD-II / logging off");
                        show(Python.getInstance().getModule("obd_mobile").callAttr("sample").toString(),"SAMPLE");
                        screen.page=3;
                        break;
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
        int rate = useObd?115200:baud;
        active = true;
        screen.status = useObd?"Looking for an OBDLink response":"Waiting for ALDL • " + rate + " baud";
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
                byte[] buf = new byte[4096];
                while (generation == id) {
                    int n = port.read(buf, 250);
                    if (id != generation) break;
                    if (n <= 0) continue;
                    long stamp = SystemClock.elapsedRealtime();
                    String result = session.callAttr("feed", (Object)Arrays.copyOf(buf, n),
                            stamp / 1000.0).toString();
                    ui.post(() -> {
                        if (id != generation) return;
                        try {
                            screen.counters = new JSONObject(result);
                            if (screen.counters.has("rpm")) {
                                show(result, "LIVE");
                                screen.last = stamp;
                                screen.status = "USB • " + rate + " baud";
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

    void logsMenu() {
        if (!ready) return;
        String[] available=logs.list((dir,n)->n.endsWith("_LOG.txt") || n.endsWith("_OBD2.jsonl") || n.endsWith("_LOG.jsonl"));
        if(available==null)available=new String[0];
        Arrays.sort(available,Collections.reverseOrder());
        String[] actions={"Replay recorded log","Open external log","Export log or bookmarks","1991 road reports","Use WinALDL log at startup"};
        final String[] files=available;
        new AlertDialog.Builder(this).setTitle("Log library • "+files.length+" recordings").setItems(actions, (d, i) -> {
            if(i==1)startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),1);
            else if(i==2)exportLog();
            else if(i==3)roadMenu();
            else if(i==4)startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),3);
            else {
                if(files==null||files.length==0){toast("No live logs yet");return;}
                String[] labels=new String[files.length];
                for(int k=0;k<files.length;k++)labels[k]=files[k]+(files[k].endsWith(".txt")?"  •  ALDL":"  •  OBD-II");
                new AlertDialog.Builder(this).setTitle("Replay • "+files.length+" recordings").setItems(labels,
                    (dialog,k)->replay(null,new File(logs,files[k]))).show();
            }
        }).show();
    }

    void advisor() {
        if (!ready) return;
        File[] files = logs.listFiles(f -> f.getName().endsWith("_LOG.txt")
                || f.getName().equals("startup-history.txt") || f.getName().endsWith("_OBD2.jsonl")
                || f.getName().endsWith("_LOG.jsonl"));
        if (files == null || files.length == 0) {
            new AlertDialog.Builder(this).setTitle("Offline Advisor")
                    .setMessage("Record ALDL data or import a WinALDL file with Logs → Use WinALDL log at startup. Samples are never recorded.")
                    .setPositiveButton("Logs", (d,i) -> logsMenu()).setNegativeButton("Close",null).show();
            return;
        }
        Arrays.sort(files, Comparator.comparingLong(File::lastModified).reversed());
        String[] options = new String[files.length];
        for (int i=0; i<files.length; i++)
            options[i] = (i==0 ? "Analyze latest • " : "Analyze • ") + files[i].getName();
        new AlertDialog.Builder(this).setTitle("Offline Advisor • "+files.length+" logs")
                .setItems(options, (dialog,i) -> {
                    analyze(files[i]);
                }).show();
    }

    private void analyze(File file) {
        toast("Analyzing on this device…");
        new Thread(() -> {
            try {
                String method=file.getName().endsWith(".jsonl")?"advisor":"advisor";
                JSONObject result = new JSONObject((file.getName().endsWith(".jsonl")
                        ? Python.getInstance().getModule("obd_mobile").callAttr(method,file.getPath())
                        : core.callAttr(method,file.getPath())).toString());
                String report = result.getString("report"), prompt = result.getString("prompt");
                ui.post(() -> {
                    if (isDestroyed() || isFinishing()) return;
                    new AlertDialog.Builder(this).setTitle("Offline Advisor • " + file.getName())
                            .setMessage(report + "\n\nGoogle AI Mode opens with the prompt. Attach the selected log in the AI page if it is not already available. The prompt may appear in browser history.\n\n" + prompt)
                            .setPositiveButton("Send me to Google", (d,i) -> google(prompt))
                            .setNeutralButton("Copy prompt", (d,i) -> {
                                getSystemService(ClipboardManager.class).setPrimaryClip(
                                        ClipData.newPlainText("ALDL summary",prompt));
                                toast("Prompt copied");
                            }).setNegativeButton("Close",null).show();
                });
            } catch (Exception e) {
                toast("Could not analyze this recording. Choose a complete ALDL or OBD-II log.");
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
            exporting = new File(logs, names[i]);
            if (names[i].endsWith("_OBD2.jsonl")) {
                new AlertDialog.Builder(this).setTitle("OBD-II export format")
                        .setItems(new String[]{"Windows OBD1and2", "Original Android snapshots"},
                                (dialog, format) -> saveAs(format == 0)).show();
            } else if(names[i].endsWith("_LOG.txt")) {
                new AlertDialog.Builder(this).setTitle("ALDL export format")
                        .setItems(new String[]{"Portable ALDL with metadata", "WinALDL text"},
                                (dialog,format)->saveAs(false,format==0)).show();
            } else saveAs(false);
        }).show();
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
                name.endsWith(".jsonl") || bundle ? "application/octet-stream" : "text/plain")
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
                            for (int t = 0; t < delay && generation == id; t += 100)
                                SystemClock.sleep(Math.min(100, delay - t));
                            ui.post(() -> {
                                if (generation != id) return;
                                show(json, "REPLAY");
                                screen.status = "Replay • " + row.optString("elapsed") + " s";
                            });
                        }
                    } finally { replay.callAttr("close"); }
                    if (!seen) throw new IOException("Empty log");
                    ui.post(() -> { if (id == generation) disconnect("End of log"); });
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
