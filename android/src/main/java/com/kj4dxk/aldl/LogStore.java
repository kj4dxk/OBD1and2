package com.kj4dxk.aldl;

import android.content.ContentResolver;
import android.content.Context;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.provider.DocumentsContract.Document;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.*;
import org.json.JSONObject;

/** A persisted document-tree library with a private working copy for the decoders. */
final class LogStore {
    private final ContentResolver resolver;
    private final Uri tree;
    private final SharedPreferences state;
    final File folder;

    LogStore(Context context, String location) throws IOException {
        resolver = context.getContentResolver();
        tree = location.isEmpty() ? null : Uri.parse(location);
        String key = tree == null ? "default" : digest(location);
        folder = tree == null ? new File(context.getFilesDir(), "logs")
                : new File(context.getFilesDir(), "log-cache/" + key);
        if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException("Cannot create log working folder");
        state = context.getSharedPreferences("log-sync-" + key, Context.MODE_PRIVATE);
    }

    private static String digest(String text) throws IOException {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes("UTF-8"));
            StringBuilder out = new StringBuilder();
            for (byte b : hash) out.append(String.format(Locale.ROOT, "%02x", b & 255));
            return out.toString();
        } catch (Exception e) { throw new IOException(e); }
    }

    private static boolean relevant(String name) {
        return name.endsWith("_LOG.txt") || name.endsWith("_LOG.jsonl") ||
                name.endsWith("_OBD2.jsonl") || name.endsWith(".aldl") ||
                name.endsWith(".meta.toml") || name.endsWith(".marks.jsonl") ||
                name.equals("startup-history.txt");
    }

    private static final class Entry {
        Uri uri;
        long size, modified;
        Entry(Uri uri, long size, long modified) {
            this.uri=uri; this.size=size; this.modified=modified;
        }
    }

    private Map<String,Entry> documents() throws IOException {
        Map<String,Entry> result = new HashMap<>();
        Uri children = DocumentsContract.buildChildDocumentsUriUsingTree(tree,
                DocumentsContract.getTreeDocumentId(tree));
        String[] columns = {Document.COLUMN_DOCUMENT_ID, Document.COLUMN_DISPLAY_NAME,
                Document.COLUMN_SIZE, Document.COLUMN_LAST_MODIFIED, Document.COLUMN_MIME_TYPE};
        try (Cursor c = resolver.query(children, columns, null, null, null)) {
            if (c == null) throw new IOException("Cannot read selected log folder");
            while (c.moveToNext()) {
                String name = c.getString(1);
                if (name == null || !relevant(name) || name.contains("/") ||
                        Document.MIME_TYPE_DIR.equals(c.getString(4))) continue;
                if (result.containsKey(name)) throw new IOException("Duplicate log name: " + name);
                result.put(name, new Entry(DocumentsContract.buildDocumentUriUsingTree(tree,c.getString(0)),
                        c.isNull(2) ? -1 : c.getLong(2), c.isNull(3) ? 0 : c.getLong(3)));
            }
        } catch (RuntimeException e) { throw new IOException("Cannot access selected log folder", e); }
        return result;
    }

    private void remember(String name, File local, Entry remote, long size, long modified) throws IOException {
        try {
            JSONObject value = new JSONObject();
            value.put("localSize",size); value.put("localTime",modified);
            value.put("remoteSize",remote.size); value.put("remoteTime",remote.modified);
            if (!state.edit().putString(name,value.toString()).commit()) throw new IOException("Cannot save log sync state");
        } catch (org.json.JSONException e) { throw new IOException(e); }
    }

    /** Never overwrite a changed document or working copy without detecting the conflict. */
    synchronized void sync() throws IOException { sync(true); }
    synchronized void sync(boolean allowImport) throws IOException {
        if (tree == null) return;
        Map<String,Entry> remote = documents();
        Set<String> names = new HashSet<>(remote.keySet());
        File[] files = folder.listFiles();
        if (files == null) throw new IOException("Cannot read log working folder");
        for (File f : files) if (f.isFile() && relevant(f.getName())) names.add(f.getName());
        for (String name : names) {
            File local = new File(folder,name);
            Entry doc = remote.get(name);
            JSONObject previous = null;
            try {
                String saved = state.getString(name,null);
                if (saved != null) previous = new JSONObject(saved);
            } catch (org.json.JSONException e) { throw new IOException(e); }
            boolean exists = local.isFile();
            boolean localChanged = exists && (previous == null || local.length()!=previous.optLong("localSize")
                    || local.lastModified()!=previous.optLong("localTime"));
            boolean remoteChanged = doc != null && (previous == null ||
                    doc.size!=previous.optLong("remoteSize") || doc.modified!=previous.optLong("remoteTime"));
            if (doc != null && exists && localChanged && remoteChanged)
                throw new IOException("Log conflict: " + name + ". Both copies were kept.");
            if (doc != null && (!exists || remoteChanged)) {
                if (!allowImport && exists) continue;
                File tmp = new File(folder,".download.tmp");
                try {
                    try (InputStream in=resolver.openInputStream(doc.uri); OutputStream out=new FileOutputStream(tmp)) {
                        if (in==null) throw new IOException("Cannot read " + name);
                        copy(in,out,Long.MAX_VALUE);
                    }
                    Files.move(tmp.toPath(),local.toPath(),StandardCopyOption.REPLACE_EXISTING);
                    remember(name,local,doc,local.length(),local.lastModified());
                } finally { tmp.delete(); }
            } else if (exists && (localChanged || doc == null)) {
                if (doc == null && previous != null && !localChanged) {
                    if (!allowImport) continue;
                    // Preserve the cached recording if a provider stops listing its document.
                    File recovery=new File(folder.getParentFile(),"log-recovery");
                    if (!recovery.isDirectory() && !recovery.mkdirs()) throw new IOException("Cannot preserve " + name);
                    File saved=new File(recovery,UUID.randomUUID()+"-"+name);
                    Files.move(local.toPath(),saved.toPath());
                    state.edit().remove(name).commit();
                    continue;
                }
                Uri uri = doc == null ? DocumentsContract.createDocument(resolver,
                        DocumentsContract.buildDocumentUriUsingTree(tree,DocumentsContract.getTreeDocumentId(tree)),
                        "application/octet-stream",name) : doc.uri;
                if (uri == null) throw new IOException("Cannot create " + name);
                long length=local.length(), modified=local.lastModified();
                long offset=0;
                OutputStream stream=null;
                if (doc!=null && previous!=null && doc.size==previous.optLong("remoteSize") &&
                        doc.size==previous.optLong("localSize") && length>doc.size &&
                        (name.endsWith(".txt") || name.endsWith(".jsonl"))) {
                    try { stream=resolver.openOutputStream(uri,"wa"); offset=doc.size; }
                    catch (IOException | UnsupportedOperationException ignored) { stream=null; }
                }
                if (stream==null) { offset=0; stream=resolver.openOutputStream(uri,"wt"); }
                try (InputStream in=new FileInputStream(local); OutputStream out=stream) {
                    if (out==null) throw new IOException("Cannot write " + name);
                    long skipped=0;
                    while (skipped<offset) {
                        long n=in.skip(offset-skipped);
                        if (n<=0) throw new EOFException("Cannot seek " + name);
                        skipped+=n;
                    }
                    copy(in,out,length-offset);
                }
                Entry updated=document(uri,name);
                remember(name,local,updated,length,modified);
            }
        }
    }

    private Entry document(Uri uri,String expected) throws IOException {
        String[] columns={Document.COLUMN_DISPLAY_NAME,Document.COLUMN_SIZE,Document.COLUMN_LAST_MODIFIED};
        try (Cursor c=resolver.query(uri,columns,null,null,null)) {
            if(c==null || !c.moveToFirst() || !expected.equals(c.getString(0)))
                throw new IOException("Provider renamed or hid "+expected);
            return new Entry(uri,c.isNull(1)?-1:c.getLong(1),c.isNull(2)?0:c.getLong(2));
        } catch(RuntimeException e) { throw new IOException("Cannot inspect "+expected,e); }
    }

    private static void copy(InputStream in, OutputStream out, long limit) throws IOException {
        byte[] buffer=new byte[16384];
        while (limit>0) {
            int n=in.read(buffer,0,(int)Math.min(buffer.length,limit));
            if (n<0) break;
            out.write(buffer,0,n); limit-=n;
        }
        if (limit!=0 && limit!=Long.MAX_VALUE) throw new EOFException("Log changed while copying");
    }
}
