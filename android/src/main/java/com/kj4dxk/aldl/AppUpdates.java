package com.kj4dxk.aldl;

import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.provider.Settings;
import androidx.core.content.FileProvider;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;
import java.util.function.Consumer;
import org.json.*;

final class AppUpdates {
    private static final String REPO="kj4dxk/OBD1and2", APK="OBD1and2-Android.apk";
    private final Dashboard app;
    private final File apk;
    private AlertDialog progress;
    private String verifiedVersion;

    AppUpdates(Dashboard app) {
        this.app=app;
        apk=new File(new File(app.getCacheDir(),"updates"),APK);
    }

    private static HttpURLConnection open(String url) throws IOException {
        HttpURLConnection conn=(HttpURLConnection)new URL(url).openConnection();
        conn.setRequestProperty("User-Agent","OBD1and2-Android");
        conn.setConnectTimeout(12000);
        conn.setReadTimeout(30000);
        conn.setUseCaches(false);
        int code=conn.getResponseCode();
        if(code!=200 || !"https".equals(conn.getURL().getProtocol())){
            conn.disconnect();
            throw new IOException("GitHub returned HTTP "+code+". Try again later.");
        }
        return conn;
    }

    private static int compare(String a,String b){
        String[] x=a.split("\\."),y=b.split("\\.");
        for(int i=0;i<3;i++){
            int result=Integer.compare(Integer.parseInt(x[i]),Integer.parseInt(y[i]));
            if(result!=0)return result;
        }
        return 0;
    }

    private static JSONObject latest() throws Exception {
        for(int page=1;page<=10;page++){
            HttpURLConnection conn=open("https://api.github.com/repos/"+REPO+"/releases?per_page=20&page="+page);
            JSONArray releases;
            try(BufferedReader in=new BufferedReader(new InputStreamReader(conn.getInputStream(),"UTF-8"))){
                StringBuilder data=new StringBuilder();
                String line;
                while((line=in.readLine())!=null){
                    data.append(line);
                    if(data.length()>4000000)throw new IOException("Unexpected release data");
                }
                releases=new JSONArray(data.toString());
            }finally{conn.disconnect();}
            JSONObject best=null;
            for(int i=0;i<releases.length();i++){
                JSONObject item=releases.getJSONObject(i);
                String tag=item.getString("tag_name");
                if(item.getBoolean("draft") || item.getBoolean("prerelease") ||
                        !tag.matches("android-v[0-9]+\\.[0-9]+\\.[0-9]+"))continue;
                if(best==null||compare(tag.substring(9),best.getString("tag_name").substring(9))>0)best=item;
            }
            if(best!=null)return best;
            if(releases.length()<20)break;
        }
        throw new IOException("No published Android version found.");
    }

    void about(Consumer<String> updateResult,Consumer<String> contributorResult){
        new Thread(()->{
            String update;
            try{
                String current=app.getPackageManager().getPackageInfo(app.getPackageName(),0).versionName;
                JSONObject release=latest();
                String available=release.getString("tag_name").substring(9);
                update=compare(available,current)>0
                        ?"Android "+available+" is available."
                        :"Android "+current+" is up to date.";
            }catch(Exception e){update="Could not check GitHub: "+String.valueOf(e.getMessage());}

            String contributors;
            try{
                HttpURLConnection conn=open("https://api.github.com/repos/"+REPO+"/contributors?per_page=100");
                JSONArray people;
                try(BufferedReader in=new BufferedReader(new InputStreamReader(conn.getInputStream(),"UTF-8"))){
                    StringBuilder data=new StringBuilder();String line;
                    while((line=in.readLine())!=null){data.append(line);if(data.length()>1000000)throw new IOException("Unexpected contributor data");}
                    people=new JSONArray(data.toString());
                }finally{conn.disconnect();}
                StringBuilder names=new StringBuilder();
                for(int i=0;i<people.length();i++){
                    JSONObject person=people.optJSONObject(i);
                    String login=person==null?"":person.optString("login","");
                    if(login.isEmpty()||login.endsWith("[bot]"))continue;
                    if(names.length()>0)names.append('\n');
                    names.append('@').append(login);
                }
                contributors=names.length()>0?names.toString():"No contributors returned by GitHub.";
            }catch(Exception e){contributors="Could not load contributors: "+String.valueOf(e.getMessage());}

            String finalUpdate=update,finalContributors=contributors;
            app.runOnUiThread(()->{
                if(app.isDestroyed()||app.isFinishing())return;
                updateResult.accept(finalUpdate);contributorResult.accept(finalContributors);
            });
        },"Android About").start();
    }

    private void fetch(JSONObject release,String version) throws Exception {
        String url="https://github.com/"+REPO+"/releases/download/android-v"+version+"/"+APK;
        JSONArray assets=release.getJSONArray("assets");
        JSONObject item=null;
        for(int i=0;i<assets.length();i++){
            JSONObject a=assets.getJSONObject(i);
            if(APK.equals(a.getString("name")) && url.equals(a.getString("browser_download_url")))item=a;
        }
        if(item==null)throw new IOException("Release APK missing");
        long size=item.getLong("size");
        String expected=item.getString("digest");
        if(size<=0||size>160000000||!expected.matches("sha256:[0-9a-f]{64}"))
            throw new IOException("Release size or checksum missing");
        File folder=apk.getParentFile();
        if(!folder.isDirectory()&&!folder.mkdirs())throw new IOException("Cannot create update folder");
        File part=File.createTempFile("update-",".apk",folder);
        try{
            MessageDigest sha=MessageDigest.getInstance("SHA-256");
            HttpURLConnection conn=open(url);
            try(InputStream in=conn.getInputStream();OutputStream out=new FileOutputStream(part)){
                byte[] buf=new byte[65536];
                int n;
                long count=0;
                while((n=in.read(buf))!=-1){
                    count+=n;
                    if(count>size)throw new IOException("APK exceeds published size");
                    sha.update(buf,0,n);
                    out.write(buf,0,n);
                }
            }finally{conn.disconnect();}
            StringBuilder hash=new StringBuilder("sha256:");
            for(byte b:sha.digest())hash.append(String.format(Locale.US,"%02x",b&255));
            if(part.length()!=size||!expected.equals(hash.toString()))throw new IOException("APK verification failed");
            verify(part,version);
            if(!part.renameTo(apk))throw new IOException("Cannot stage the update");
        }finally{part.delete();}
    }

    // Android 10 PackageManager.getPackageArchiveInfo only collects certificates
    // when GET_SIGNATURES is present. Still compare the actual current signers.
    @SuppressWarnings("deprecation")
    private void verify(File file,String version) throws Exception {
        PackageManager pm=app.getPackageManager();
        PackageInfo current=pm.getPackageInfo(app.getPackageName(),PackageManager.GET_SIGNING_CERTIFICATES);
        PackageInfo next=pm.getPackageArchiveInfo(file.getAbsolutePath(),
                PackageManager.GET_SIGNATURES | PackageManager.GET_SIGNING_CERTIFICATES);
        if(next==null) throw new IOException("Android could not read or verify the downloaded APK.");
        if(!current.packageName.equals(next.packageName))
            throw new IOException("The APK belongs to a different app.");
        if(!version.equals(next.versionName))
            throw new IOException("Expected Android "+version+" but downloaded "+next.versionName+".");
        if(next.getLongVersionCode()<=current.getLongVersionCode())
            throw new IOException("Build "+next.getLongVersionCode()+" is not newer than installed build "+current.getLongVersionCode()+".");
        if(current.signingInfo==null || next.signingInfo==null)
            throw new IOException("Android could not read the "+(current.signingInfo==null?"installed":"downloaded")+" signing certificate.");
        android.content.pm.Signature[] installed=current.signingInfo.getApkContentsSigners();
        android.content.pm.Signature[] downloaded=next.signingInfo.getApkContentsSigners();
        if(installed==null || installed.length==0 || !Arrays.equals(installed,downloaded))
            throw new IOException("The APK signer differs from the installed app. Keep the existing app installed.");
    }

    void check(){
        if(progress!=null)return;
        verifiedVersion=null;
        progress=new AlertDialog.Builder(app).setTitle("Update from GitHub")
                .setMessage("Checking Android releases…").setCancelable(false).show();
        new Thread(()->{
            try{
                String current=app.getPackageManager().getPackageInfo(app.getPackageName(),0).versionName;
                JSONObject release=latest();
                String version=release.getString("tag_name").substring(9);
                if(compare(version,current)<=0){
                    finish("Android "+current+" is up to date.",null);
                    return;
                }
                app.runOnUiThread(()->{if(progress!=null)progress.setMessage("Downloading Android "+version+"…");});
                fetch(release,version);
                finish(null,version);
            }catch(Exception e){
                String reason=String.valueOf(e.getMessage());
                if(reason.contains("EPERM"))reason="Network permission unavailable. Restart the tablet once after upgrading, then retry.";
                finish("Update failed. "+reason,null);
            }
        },"Android update").start();
    }

    private void finish(String message,String version){
        app.runOnUiThread(()->{
            close();
            if(app.isDestroyed()||app.isFinishing())return;
            if(version==null){notice(message);return;}
            verifiedVersion=version;
            install();
        });
    }

    void close(){
        if(progress!=null)progress.dismiss();
        progress=null;
    }

    private void notice(String text){
        new AlertDialog.Builder(app).setTitle("Update from GitHub").setMessage(text)
                .setPositiveButton("OK",null).show();
    }

    void install(){
        if(verifiedVersion==null)return;
        if(app.busyRecording()){
            notice("Disconnect USB or stop replay before installing. Your current session is still running.");
            return;
        }
        try{
            if(!app.getPackageManager().canRequestPackageInstalls()){
                new AlertDialog.Builder(app).setTitle("Allow OBD1and2 updates")
                    .setMessage("Enable Allow from this source for OBD1and2, then return to finish installing Android "+verifiedVersion+".")
                    .setNegativeButton("Later",null)
                    .setPositiveButton("Settings",(d,i)->{
                        try{
                            app.startActivityForResult(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                    Uri.parse("package:"+app.getPackageName())),71);
                        }catch(RuntimeException e){notice("Open Android settings to allow installs from OBD1and2.");}
                    }).show();
                return;
            }
            verify(apk,verifiedVersion);
            Uri uri=FileProvider.getUriForFile(app,app.getPackageName()+".updates",apk);
            app.startActivity(new Intent(Intent.ACTION_VIEW)
                    .setDataAndType(uri,"application/vnd.android.package-archive")
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
        }catch(Exception e){notice("Could not open the installer. "+e.getMessage());}
    }
}
