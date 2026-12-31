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
    private PyObject core;
    private Cluster screen;
    private File logs, exporting;
    private boolean ready, active, replaying;
    private int baud = 4800;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        screen = new Cluster(this);
        setContentView(screen);
        manager = (UsbManager)getSystemService(USB_SERVICE);
        IntentFilter filter = new IntentFilter(PERMISSION);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(permission, filter, RECEIVER_NOT_EXPORTED);
        else registerReceiver(permission, filter);
        logs = new File(getFilesDir(), "logs");
        logs.mkdirs();
        worker.execute(() -> {
            try {
                if (!Python.isStarted()) Python.start(new AndroidPlatform(getApplicationContext()));
                core = Python.getInstance().getModule("mobile");
                String saved = core.callAttr("previous", logs.getAbsolutePath()).toString();
                ui.post(() -> {
                    ready = true;
                    screen.status = "Choose a USB cable or open a log";
                    if (!saved.isEmpty()) show(saved, "SAVED");
                });
            } catch (RuntimeException e) {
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
            screen.values = new JSONObject(json);
            screen.source = source;
            screen.last = SystemClock.elapsedRealtime();
            screen.invalidate();
        } catch (JSONException e) { screen.status = "Invalid data"; }
    }

    private void disconnect(String reason) {
        generation++;
        pending = null;
        active = false;
        replaying = false;
        if (screen.source.equals("REPLAY")) screen.source = "SAVED";
        if (screen.source.equals("LIVE")) screen.source = "STALE";
        screen.status = reason;
    }

    @Override protected void onDestroy() {
        disconnect("Closed");
        unregisterReceiver(permission);
        worker.shutdown();
        ui.removeCallbacksAndMessages(null);
        super.onDestroy();
    }

    private final BroadcastReceiver permission = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) {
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
        if (active || pending != null || replaying) choices.add(replaying ? "Stop replay" : "Disconnect USB");
        new AlertDialog.Builder(this).setTitle(ports.isEmpty() ? "No USB serial adapter detected" :
            "Select WinALDL sampling cable • " + baud + " baud")
            .setItems(choices.toArray(new String[0]), (dialog, i) -> {
                if (i < ports.size()) {
                    disconnect("Waiting for permission");
                    UsbSerialPort port = ports.get(i);
                    UsbDevice dev = port.getDriver().getDevice();
                    if (manager.hasPermission(dev)) connect(port);
                    else {
                        pending = port;
                        Intent reply = new Intent(PERMISSION).setPackage(getPackageName())
                                .putExtra("request", generation);
                        manager.requestPermission(dev, PendingIntent.getBroadcast(this, generation,
                                reply, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
                    }
                    return;
                }
                switch (i - ports.size()) {
                    case 0: case 1:
                        disconnect("Simulated readings • logging off");
                        show(core.callAttr("sample", i == ports.size() ? 23 : 20).toString(), "SAMPLE");
                        screen.page = 0;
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
                    default: disconnect("Disconnected");
                }
            }).show();
    }

    private void connect(UsbSerialPort port) {
        int id = ++generation;
        int rate = baud;
        active = true;
        screen.status = "Waiting for ALDL • " + rate + " baud";
        screen.counters = new JSONObject();
        if (screen.source.equals("SAMPLE")) {
            screen.source = "WAITING";
            screen.values = new JSONObject();
        }
        worker.execute(() -> {
            UsbDeviceConnection connection = null;
            try {
                UsbDevice dev = port.getDriver().getDevice();
                if (id != generation) return;
                connection = manager.openDevice(dev);
                if (connection == null) throw new IOException("Unavailable");
                port.open(connection);
                port.setParameters(rate, 8, UsbSerialPort.STOPBITS_1, UsbSerialPort.PARITY_NONE);
                port.setDTR(true);
                port.setRTS(true);
                PyObject session = core.callAttr("Session", logs.getAbsolutePath());
                byte[] buf = new byte[4096];
                while (generation == id) {
                    int n = port.read(buf, 250);
                    if (n == 0) continue;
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
                    if (id == generation) disconnect("USB stopped • choose cable to retry");
                });
            } finally {
                try { port.close(); } catch (Exception ignored) {}
                if (connection != null) connection.close();
            }
        });
    }

    private void roadMenu() {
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
        String[] names = logs.list((d, n) -> n.endsWith("_LOG.txt") || n.endsWith(".marks.jsonl"));
        if (names == null || names.length == 0) {
            Toast.makeText(this, "No live logs yet", Toast.LENGTH_SHORT).show();
            return;
        }
        Arrays.sort(names, Collections.reverseOrder());
        new AlertDialog.Builder(this).setTitle("Export log").setItems(names, (d, i) -> {
            exporting = new File(logs, names[i]);
            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("text/plain")
                    .putExtra(Intent.EXTRA_TITLE, names[i]), 2);
        }).show();
    }

    @Override protected void onActivityResult(int request, int code, Intent result) {
        super.onActivityResult(request, code, result);
        if (code != RESULT_OK || result == null || result.getData() == null) return;
        Uri uri = result.getData();
        if (request == 2 && exporting != null) {
            File file = exporting;
            new Thread(() -> {
                try (InputStream in = new FileInputStream(file);
                     OutputStream out = getContentResolver().openOutputStream(uri)) {
                    copy(in, out);
                    toast("Log exported");
                } catch (Exception e) { toast("Export failed"); }
            }).start();
        } else if (request == 1) {
            disconnect("Opening log");
            replaying = true;
            screen.counters = new JSONObject();
            int id = generation;
            worker.execute(() -> {
                File tmp = new File(getCacheDir(), "import.txt");
                try {
                    try (InputStream in = getContentResolver().openInputStream(uri);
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
    }

    private void toast(String message) {
        ui.post(() -> Toast.makeText(this, message, Toast.LENGTH_SHORT).show());
    }

    private static void copy(InputStream in, OutputStream out) throws IOException {
        byte[] buffer = new byte[16384];
        for (int n; (n = in.read(buffer)) != -1;) out.write(buffer, 0, n);
    }
}
