package com.kj4dxk.aldl;

import android.graphics.*;
import android.os.SystemClock;
import android.view.*;
import java.util.Locale;
import org.json.*;

final class Cluster extends View {
    private static final int BG=0xff081219, PANEL=0xff11242f, LINE=0xff27404e,
        WHITE=0xfff4f9fa, GRAY=0xffa5bcc7, GREEN=0xff5ce5b4, BLUE=0xff63c7ff, AMBER=0xffffc263;
    private final Dashboard activity;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final String[] obdPages={"Gauges","Live PIDs","Focused","DTCs","Readiness","ECUs","Raw data","Logs","AI Advisor","Config","About"};
    private final String[] pages={"Gauges","Dashboard","Focused","DTCs","Flags","Maps","Raw data","Logs","AI Advisor","Config","About"};
    private final String[] keys={"rpm","mph","coolant","volts","map","throttle","oxygen","iac","int","blm","knock","cross"};
    private final String[] labels={"Engine","Speed","Coolant","Battery","MAP","Throttle","Oxygen","IAC","Integrator","Block learn","Knocks","O2 crosses"};
    private final String[] units={"rpm","mph","°F","V","kPa","%","V","steps","","","",""};
    JSONObject values = new JSONObject(), counters = new JSONObject();
    String source="WAITING", status="Starting decoder";
    String aboutUpdate="Checking GitHub…", aboutContributors="Loading contributors…";
    private final String appVersion;
    int page;
    long last;
    private boolean menuExpanded;
    private float scale, left, top;

    Cluster(Dashboard context) {
        super(context);
        activity=context;
        String version;
        try{
            android.content.pm.PackageInfo info=context.getPackageManager().getPackageInfo(context.getPackageName(),0);
            version="Android "+info.versionName+"  /  build "+info.getLongVersionCode();
        }catch(android.content.pm.PackageManager.NameNotFoundException e){version="Android version unavailable";}
        appVersion=version;
        setClickable(true);
        setContentDescription("ALDL dashboard. Tap the menu button to navigate, or Source to choose a cable or log.");
    }

    private void text(Canvas c, String str, float x,float y,float size,int color,float width,boolean centered) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(color);
        p.setTypeface(size>=30?Typeface.DEFAULT_BOLD:Typeface.DEFAULT);
        p.setTextAlign(centered?Paint.Align.CENTER:Paint.Align.LEFT);
        p.setTextSize(size);
        float measured=p.measureText(str);
        if (measured>width) p.setTextSize(size*width/measured);
        c.drawText(str,x,y,p);
    }

    private void box(Canvas c,float x,float y,float w,float h,int color) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(color);
        c.drawRoundRect(x,y,x+w,y+h,12,12,p);
    }

    private String value(int i) { return values.optString(keys[i],"—"); }

    private void dial(Canvas c,int index,float x,int color,float maximum,boolean focus) {
        // Give the primary Gauges page a little more visual weight on compact
        // displays, where the whole dashboard otherwise scales down uniformly.
        float compact=focus?1:Math.max(0,Math.min(1,(.86f-scale)/.18f));
        float y=focus?235:235-10*compact, r=focus?145:135+15*compact;
        float ratio=(float)Math.min(1,Math.max(0,values.optDouble(keys[index],0)/maximum));
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(16+2*compact);
        p.setColor(LINE);
        c.drawArc(x-r,y-r,x+r,y+r,140,260,false,p);
        p.setColor(color);
        c.drawArc(x-r,y-r,x+r,y+r,140,260*ratio,false,p);
        p.setStrokeWidth(2);
        for(int i=0;i<=20;i++){
            double angle=Math.toRadians(140+13*i);
            float a=(float)Math.cos(angle), b=(float)Math.sin(angle);
            float end=r-(i%5==0?27:19);
            p.setColor(i%5==0?WHITE:GRAY);
            c.drawLine(x+a*(r-12),y+b*(r-12),x+a*end,y+b*end,p);
        }
        p.setStyle(Paint.Style.FILL);
        p.setColor(color);
        double angle=Math.toRadians(140+260*ratio);
        if(values.has(keys[index])) c.drawCircle(x+r*(float)Math.cos(angle),y+r*(float)Math.sin(angle),11,p);
        float labelSize=23+2*compact, valueSize=64+8*compact, unitSize=22+2*compact;
        text(c,labels[index],x,y-29,labelSize,GRAY,163,true);
        text(c,value(index),x,y+38,valueSize,WHITE,185,true);
        text(c,units[index],x,y+77,unitSize,color,110,true);
        text(c,"0",x-(r-32),y+129,19+compact,GRAY,60,true);
        text(c,Integer.toString((int)maximum),x+(r-32),y+129,19+compact,GRAY,70,true);
    }

    private void cell(Canvas c,int i,int column,int row,boolean strip){
        int x=16+column*244,y=strip?385+row*103:85+row*136;
        box(c,x,y,236,strip?94:126,PANEL);
        JSONObject notes=values.optJSONObject("notes");
        String note=notes==null?"":notes.optString(keys[i],"");
        int tint=i==5 && values.has("tpsColor") ? Color.parseColor(values.optString("tpsColor")) : GRAY;
        text(c,isObd()&&i==8?"Short trim %":isObd()&&i==9?"Long trim %":labels[i],x+16,y+29,21,GRAY,203,false);
        if(!strip && !note.isEmpty()) text(c,note,x+16,y+49,17,tint,203,false);
        text(c,value(i),x+15,y+(strip?76:93),strip?38:44,WHITE,134,false);
        text(c,units[i],x+160,y+(strip?74:91),22,BLUE,68,false);
    }

    private void gaugeCell(Canvas c,float x,float y,float width,String label,String reading,String unit,int tint){
        box(c,x,y,width,74,PANEL);
        text(c,label,x+12,y+24,20,GRAY,width-24,false);
        String display=reading+(unit.isEmpty()?"":" "+unit);
        p.setStyle(Paint.Style.FILL);p.setColor(tint);p.setTypeface(Typeface.DEFAULT_BOLD);
        p.setTextAlign(Paint.Align.RIGHT);p.setTextSize(30);
        float measured=p.measureText(display);
        if(measured>width-24)p.setTextSize(30*(width-24)/measured);
        c.drawText(display,x+width-12,y+60,p);
    }

    private String gaugeReading(int i){
        if(!isObd() && (i==8||i==9) && values.has(keys[i])){
            double raw=values.optDouble(keys[i],128);
            return String.format(Locale.US,"%+.1f%% (%d)",(raw-128)*100/128,Math.round(raw));
        }
        return value(i);
    }

    private void detail(Canvas c,int row,String label,String val) {
        int y=86+row*50;
        box(c,16,y,968,46,PANEL);
        text(c,label,30,y+31,21,GRAY,194,false);
        text(c,val,242,y+31,23,WHITE,725,false);
    }

    private static final int RAIL=172, HEIGHT=680, MENU_STEP=59;
    private static final int GAUGE_HEIGHT=580;
    private int offset, limit, metric;
    int logSelection=-1, advisorPage;
    String[] logNames=new String[0];
    String advisorReport="Choose a log to analyze locally.", advisorPrompt="", advisorName="";
    private float startY;
    private final String[] metrics={"Samples","BLM","INT","O2 volts"};
    private final String[] more={"TPS voltage","MAP voltage","Idle target","Pump switch"};
    private final String[] moreUnits={"V","V","rpm","V"};
    private JSONArray array(String key){
        JSONArray a=values.optJSONArray(key);
        return a==null ? new JSONArray() : a;
    }
    private void button(Canvas c,int x,int y,int w,String title,boolean on){
        box(c,x,y,w,56,on?LINE:PANEL);
        text(c,title,x+w/2f,y+36,23,on?GREEN:WHITE,w-16,true);
    }
    private void pager(Canvas c,int total,int size){
        limit=Math.max(0,(total-1)/size);
        offset=Math.min(offset,limit);
        button(c,16,609,196,"Previous",offset>0);
        text(c,(offset+1)+"  /  "+(limit+1),500,645,24,GRAY,220,true);
        button(c,788,609,196,"Next",offset<limit);
    }
    boolean isObd(){return "OBD-II".equals(values.optString("stream"));}
    private void pids(Canvas c,boolean raw){
        JSONArray a=array("pids");
        pager(c,a.length(),10);
        for(int i=0;i<10;i++){
            JSONArray r=a.optJSONArray(offset*10+i);
            if(r==null)break;
            int y=86+i*51;
            box(c,16,y,968,47,PANEL);
            text(c,r.optString(0),29,y+31,19,GRAY,105,false);
            text(c,r.optString(1),151,y+31,22,BLUE,52,false);
            text(c,r.optString(2),218,y+31,21,WHITE,436,false);
            text(c,raw?r.optString(5):r.optString(3)+" "+r.optString(4),683,y+31,22,GREEN,285,false);
        }
    }

    private void obdFaults(Canvas c){
        JSONArray a=array("dtcs"), missing=array("unread");
        String note=missing.length()==0?"All three services answered":"No reply or incomplete: "+missing.toString().replaceAll("[\\[\\]\\\"]","");
        text(c,note,20,114,22,missing.length()>0?AMBER:GRAY,960,false);
        if(a.length()==0)text(c,missing.length()==3?"No diagnostic response":"No codes in received replies",500,310,32,WHITE,940,true);
        pager(c,a.length(),8);
        for(int i=0;i<8;i++){
            JSONArray r=a.optJSONArray(offset*8+i);
            if(r==null)break;
            int y=136+i*57;
            box(c,16,y,968,52,PANEL);
            text(c,r.optString(0),36,y+35,28,AMBER,190,false);
            text(c,r.optString(1),288,y+35,23,WHITE,320,false);
            text(c,"ECU "+r.optString(2),680,y+35,22,BLUE,278,false);
        }
    }

    private void faults(Canvas c){
        JSONArray a=array("dtcs");
        int count=array("codes").length(), seen=0;
        for(int i=0;i<a.length();i++) if(a.optJSONArray(i).optInt(4)>0) seen++;
        text(c,count+" reported   /   "+seen+" seen in "+values.optInt("frames")+(values.optInt("frames")==1?" frame":" frames"),20,111,26,
                count>0?AMBER:GREEN,680,false);
        text(c,"PROM  "+values.optString("prom"),860,110,21,GRAY,235,true);
        pager(c,a.length(),8);
        for(int i=0;i<8;i++){
            JSONArray row=a.optJSONArray(i+offset*8);
            if(row==null)break;
            int y=129+i*58, hits=row.optInt(4);
            boolean set=row.optBoolean(3);
            box(c,16,y,968,54,set?0xff482c20:PANEL);
            text(c,row.optString(0),34,y+36,29,set?AMBER:BLUE,63,false);
            text(c,row.optString(1),109,y+35,23,hits>0?WHITE:GRAY,505,false);
            text(c,row.optString(2),629,y+35,19,GRAY,146,false);
            text(c,set?"Reported":hits>0?"Earlier":"—",844,y+35,21,set?AMBER:hits>0?BLUE:GRAY,124,true);
            text(c,""+hits,942,y+35,20,WHITE,66,true);
        }
    }
    private void focused(Canvas c){
        JSONArray frames=array("recent");
        int n=isObd()?10:values.optString("stream").equals("A058")?14:16;
        pager(c,n,9);
        text(c,"Signal",30,108,21,GRAY,200,false);
        String[] names={"Latest","−1","−2","−3"};
        for(int j=0;j<4;j++) text(c,names[j],360+j*176,108,22,j==0?GREEN:GRAY,150,true);
        for(int i=0;i<9;i++){
            int k=i+offset*9,y=124+i*52;
            if(k>=n)break;
            box(c,16,y,968,48,PANEL);
            String label=k<12?labels[k]:more[k-12],unit=k<12?units[k]:moreUnits[k-12];
            if(isObd() && k>=8){label=k==8?"Short trim":"Long trim";unit="%";}
            text(c,label+"  "+unit,29,y+32,22,WHITE,239,false);
            for(int j=0;j<4;j++){
                JSONArray r=frames.optJSONArray(j);
                text(c,r==null||r.isNull(k)?"—":r.optString(k),360+j*176,y+33,25,j==0?GREEN:GRAY,154,true);
            }
        }
    }
    private void bits(Canvas c,boolean flags){
        JSONArray a=array(flags?"flags":"fields");
        pager(c,a.length(),10);
        for(int i=0;i<10;i++){
            int k=i+offset*10,y=86+i*51;
            if(k>=a.length())break;
            box(c,16,y,968,47,PANEL);
            if(flags){
                JSONArray r=a.optJSONArray(k);
                text(c,r.optString(0),32,y+31,20,BLUE,155,false);
                text(c,r.optString(1),202,y+31,22,WHITE,654,false);
                text(c,isObd()?(r.optBoolean(2)?"YES":"NO"):(r.optBoolean(2)?"SET":"OFF"),918,y+31,22,r.optBoolean(2)?GREEN:GRAY,99,true);
            }else{
                int v=array("octets").optInt(k);
                text(c,"Byte "+(k+1),32,y+31,21,GRAY,129,false);
                text(c,a.optString(k),185,y+31,23,WHITE,230,false);
                text(c,String.valueOf(v),470,y+31,23,GREEN,90,false);
                text(c,String.format(Locale.US,"0x%02X",v),615,y+31,23,BLUE,100,false);
                text(c,Integer.toBinaryString(v+256).substring(1),782,y+31,22,WHITE,180,false);
            }
        }
    }
    private void maps(Canvas c){
        for(int i=0;i<4;i++)button(c,16+i*244,84,235,metrics[i],metric==i);
        text(c,"MAP kPa  /  RPM     •     Running frames in this session",20,180,22,GRAY,958,false);
        for(int x=0;x<21;x++){
            if(x%2==0)text(c,""+(250*x),105+x*42,219,17,GRAY,75,true);
            for(int y=0;y<12;y++){
                if(x==0)text(c,""+(10*y),46,252+(11-y)*31,18,GRAY,63,true);
                box(c,85+x*42,231+(11-y)*31,40,29,PANEL);
            }
        }
        JSONArray bins=array("bins");
        for(int i=0;i<bins.length();i++){
            JSONArray r=bins.optJSONArray(i);
            int x=85+r.optInt(0)*42,y=231+(11-r.optInt(1))*31;
            double v=r.optDouble(2+metric);
            int tint=metric==0?0xff21506a:v<(metric==3?.45:128)?0xff15536b:0xff704524;
            box(c,x,y,40,29,tint);
            text(c,metric==3?String.format(Locale.US,"%.2f",v):""+Math.round(v),x+20,y+21,16,WHITE,38,true);
        }
        text(c,"Observed averages   /   "+values.optInt("frames")+" frames   /   PROM "+values.optString("prom"),20,646,22,GRAY,930,false);
    }

    private void library(Canvas c){
        text(c,"Log library  ·  "+logNames.length+" recordings",20,109,27,WHITE,720,false);
        button(c,780,78,204,"More options",false);
        limit=Math.max(0,(logNames.length-1)/8);offset=Math.min(offset,limit);
        if(logNames.length==0)text(c,"No recordings yet",500,320,30,GRAY,900,true);
        for(int i=0;i<8;i++){
            int k=offset*8+i,y=134+i*51;
            if(k>=logNames.length)break;
            box(c,16,y,968,47,k==logSelection?LINE:PANEL);
            text(c,logNames[k],32,y+32,23,k==logSelection?GREEN:WHITE,750,false);
            text(c,logNames[k].endsWith(".txt")?"ALDL":"OBD-II",910,y+32,20,BLUE,125,true);
        }
        button(c,16,552,236,"Replay",false);button(c,260,552,236,"Open file",false);
        button(c,504,552,236,"Export",false);button(c,748,552,236,"AI Advisor",true);
        button(c,16,614,196,"Previous",offset>0);button(c,788,614,196,"Next",offset<limit);
        text(c,(offset+1)+" / "+(limit+1),500,650,22,GRAY,250,true);
    }

    private java.util.ArrayList<String> advisorLines(){
        java.util.ArrayList<String> lines=new java.util.ArrayList<>();
        p.setTypeface(Typeface.DEFAULT);p.setTextSize(24);
        for(String paragraph:advisorReport.split("\\n",-1)){
            String line="";
            for(String word:paragraph.split(" +")){
                String candidate=line.isEmpty()?word:line+" "+word;
                if(!line.isEmpty()&&p.measureText(candidate)>920){lines.add(line);line=word;}
                else line=candidate;
            }
            lines.add(line);
        }
        return lines;
    }

    private void advisorScreen(Canvas c){
        text(c,"AI Advisor  ·  Offline analysis",20,109,27,WHITE,940,false);
        text(c,advisorName.isEmpty()?"No log selected":advisorName,20,142,21,BLUE,950,false);
        java.util.ArrayList<String> lines=advisorLines();
        limit=Math.max(0,(lines.size()-1)/13);advisorPage=Math.min(advisorPage,limit);
        box(c,16,154,968,365,PANEL);
        for(int i=0;i<13;i++){
            int k=advisorPage*13+i;if(k>=lines.size())break;
            text(c,lines.get(k),32,182+i*26,24,WHITE,928,false);
        }
        button(c,16,526,196,"Previous",advisorPage>0);button(c,788,526,196,"Next",advisorPage<limit);
        text(c,(advisorPage+1)+" / "+(limit+1),500,562,22,GRAY,250,true);
        button(c,16,609,308,"Choose log",false);button(c,338,609,308,"Copy prompt",false);
        button(c,660,609,324,"Send me to Google",true);
    }

    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        c.drawColor(BG);
        boolean showMenu=page!=0||menuExpanded;
        float layoutWidth=showMenu?1000+RAIL:1000,
                layoutHeight=showMenu?HEIGHT:activity.replayAvailable?650:GAUGE_HEIGHT;
        scale=Math.min(getWidth()/layoutWidth,getHeight()/layoutHeight);
        left=(getWidth()-layoutWidth*scale)/2; top=(getHeight()-layoutHeight*scale)/2;
        c.save(); c.translate(left,top); c.scale(scale,scale);
        double age=(SystemClock.elapsedRealtime()-last)/1000.0;
        if(source.equals("LIVE") && age>=5) source="STALE";
        int count=array("codes").length();
        if(showMenu){
            for(int i=0;i<pages.length;i++){
                int y=i*MENU_STEP;
                box(c,5,y+2,164,55,i==page?LINE:PANEL);
                if(i==page)box(c,5,y+8,5,43,GREEN);
                String title=isObd()?obdPages[i]:pages[i];
                text(c,title+(i==3&&count>0?"  "+count:""),20,y+38,23,
                        i==3&&count>0?AMBER:i==page?GREEN:GRAY,142,false);
            }
            c.translate(RAIL,0);
        }
        if(!showMenu){
            box(c,8,7,58,58,PANEL);
            p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(4);p.setColor(WHITE);
            for(int i=0;i<3;i++)c.drawLine(22,23+i*13,52,23+i*13,p);
            p.setStyle(Paint.Style.FILL);
        }
        text(c,"OBD1and2",showMenu?18:80,48,31,WHITE,showMenu?178:125,false);
        text(c,source,216,46,22,source.equals("LIVE")?GREEN:AMBER,115,false);
        text(c,values.optString("stream","ALDL 160"),357,46,23,BLUE,143,false);
        String info=source.equals("OFFLINE") ? "Last values / log stopped"
                :source.equals("STALE") ? "No frames / log paused"
                :source.equals("LIVE")
                ?String.format(Locale.US,"%.1f s   /   %s Hz",age,source.equals("LIVE")?values.optString("hz","—"):"0")
                :values.optString("loop","")+(values.has("loop")?" loop":"");
        if(page==0){
            String loop=isObd()?"OBD-II":values.optString("loop","—")+" loop";
            text(c,loop,510,46,22,GRAY,130,false);
            box(c,648,7,150,60,count>0?0xff482c20:PANEL);
            text(c,"View DTC ("+count+")",723,46,21,count>0?AMBER:BLUE,140,true);
        }else text(c,info,510,46,22,GRAY,272,false);
        box(c,811,6,173,64,GREEN);
        text(c,"Source",898,46,25,BG,150,true);
        limit=0;
        if(page==7){
            library(c);
        }else if(page==8){
            advisorScreen(c);
        }else if(page==0&&!showMenu){
            dial(c,0,180,GREEN,6000,true);
            dial(c,1,500,BLUE,120,true);
            dial(c,2,820,AMBER,300,true);
            if(isObd()){
                int[] sensors={3,4,5,8,9};
                for(int i=0;i<sensors.length;i++)
                    gaugeCell(c,16+(i%3)*328,410+(i/3)*82,316,
                            i==3?"Short trim":i==4?"Long trim":labels[sensors[i]],value(sensors[i]),units[sensors[i]],BLUE);
                gaugeCell(c,16+2*328,492,316,"Primary ECU",values.optString("prom","—"),array("pids").length()+" PIDs",BLUE);
            }else for(int i=0;i<8;i++)
                gaugeCell(c,16+(i%4)*244,410+(i/4)*82,236,labels[i+3],gaugeReading(i+3),units[i+3],BLUE);
        }else if(page==0){
            dial(c,0,171,GREEN,6000,false);
            dial(c,1,500,BLUE,120,false);
            dial(c,2,829,AMBER,300,false);
            if(isObd()){
                int[] sensors={3,4,5,8,9};
                for(int i=0;i<5;i++)gaugeCell(c,16+(i%3)*328,410+(i/3)*82,316,
                        i==3?"Short trim":i==4?"Long trim":labels[sensors[i]],value(sensors[i]),units[sensors[i]],BLUE);
                gaugeCell(c,672,492,316,"Primary ECU",values.optString("prom","—"),array("pids").length()+" PIDs",BLUE);
            }else for(int i=0;i<8;i++)
                gaugeCell(c,16+(i%4)*244,410+(i/4)*82,236,labels[i+3],gaugeReading(i+3),units[i+3],BLUE);
        }else if(isObd() && page==5){
            JSONArray ecus=array("ecus");
            pager(c,ecus.length(),5);
            for(int i=0;i<5;i++){
                JSONArray row=ecus.optJSONArray(offset*5+i);
                if(row==null)break;
                int y=85+i*101;
                box(c,16,y,968,95,PANEL);
                text(c,"ECU "+row.optString(0)+"   /   "+row.optInt(1)+" supported PIDs",32,y+31,22,BLUE,920,false);
                String ids=row.optString(2);
                for(int j=0;j<3 && j*96<ids.length();j++)
                    text(c,ids.substring(j*96,Math.min(ids.length(),(j+1)*96)),32,y+51+j*19,17,WHITE,930,false);
            }
        }else if(isObd() && (page==1||page==6)){
            pids(c,page==6);
        }else if(isObd() && page==3){
            obdFaults(c);
        }else if(page==1){
            for(int i=0;i<12;i++)cell(c,i,i%4,i/4,false);
            detail(c,9,"PROM / Loop",values.optString("prom","—")+"     "+values.optString("loop","—"));
        }else if(page==9){
            detail(c,0,"Input",status);
            detail(c,1,isObd()?"Primary ECU":"Stream / PROM",values.optString("stream","Auto A058 / A179")+"   /   "+values.optString("prom","—"));
            if(isObd()){
                detail(c,2,"Cycles",values.optString("frames"));
                detail(c,3,"PID values",""+array("pids").length());
                detail(c,4,"DTC polling","Stored, pending and permanent / 15 s");
            }else{
            detail(c,2,"UART samples",counters.optString("samples","0")+"      Confirming "+counters.optString("verifying","0")+" / 3");
            detail(c,3,"Frames",counters.optString("count","0")+" accepted     "+counters.optString("bad","0")+" invalid length");
            detail(c,4,"Loop",values.optString("loop","—"));
            }
            detail(c,5,"Trouble codes",isObd()?count+" codes / "+array("unread").length()+" services unavailable":values.has("codes")?count+" reported in latest frame":"Waiting for data");
            detail(c,6,source.equals("LIVE")?"Log":"Last log",values.optString("log","No active recording"));
            detail(c,7,"Frame (hex)",values.optString("raw","—"));
            detail(c,8,"Protocol",isObd()?"OBD-II / read-only queries":"GM ALDL   /   160 baud   /   receive only");
            button(c,16,538,968,"Log destination · Choose folder",false);
            button(c,16,609,337,"USB source · Auto",false);
            button(c,363,609,238,"Specification",false);
            button(c,611,609,373,"Update from GitHub",true);
        }else if(page==10){
            detail(c,0,"Version",appVersion);
            detail(c,1,"Built by","@kj4dxk");
            detail(c,2,"GitHub update",aboutUpdate);
            text(c,"Contributors on GitHub  ·  top contributors",30,282,24,BLUE,900,false);
            String[] people=aboutContributors.split("\\n");
            for(int i=0;i<Math.min(people.length,10);i++)
                text(c,people[i],38,320+i*27,21,WHITE,880,false);
            button(c,16,609,465,"Check / install update",false);
            button(c,499,609,485,"Full contributor list",false);
        }else if(!values.has("raw")){
            text(c,"Waiting for ALDL data",500,295,38,WHITE,870,true);
            text(c,"Choose Source for USB or a saved log.",500,355,25,GRAY,890,true);
        }else if(page==2)focused(c);
        else if(page==3)faults(c);
        else if(page==4)bits(c,true);
        else if(page==5)maps(c);
        else if(page==6)bits(c,false);
        if(page==1){
            box(c,16,598,968,67,count>0?0xff482c20:PANEL);
            text(c,!values.has("codes")?"Waiting for ALDL data":isObd()&&count==0&&array("unread").length()>0?"DTC services unavailable - see details":count>0?"DTC   "+array("codes").optString(0)+(count>1?"   +"+(count-1):""):"No codes reported in this frame",34,641,24,count>0?AMBER:GRAY,775,false);
            text(c,"View DTCs",899,641,21,BLUE,145,true);
        }
        if(page==0 && activity.replayAvailable){
            button(c,16,584,312,"Play",activity.replayState.equals("playing"));
            button(c,344,584,312,"Pause",activity.replayState.equals("paused"));
            button(c,672,584,312,"Stop",false);
        }
        c.restore();
        postInvalidateDelayed(500);
    }

    void resetPaging(){offset=0;}
    void showGauges(){page=0;menuExpanded=false;resetPaging();invalidate();}
    private void select(int i){
        if(i<0||i>=pages.length)return;
        if(i==7)activity.logsMenu();
        else if(i==8)activity.advisor();
        else {page=i;offset=0;menuExpanded=false;if(i==10)activity.refreshAbout();}
        invalidate();
    }
    @Override public boolean onTouchEvent(MotionEvent event){
        if(scale<=0)return true;
        boolean showMenu=page!=0||menuExpanded;
        float viewportX=(event.getX()-left)/scale;
        float x=viewportX-(showMenu?RAIL:0),y=(event.getY()-top)/scale;
        if(event.getAction()==MotionEvent.ACTION_DOWN)startY=y;
        if(event.getAction()!=MotionEvent.ACTION_UP || y<0||y>=(showMenu?HEIGHT:activity.replayAvailable?650:GAUGE_HEIGHT)||
                (showMenu?(x< -RAIL||x>=1000):(x<0||x>=1000)))return true;
        if(x<0)select((int)y/MENU_STEP);
        else if(page==0&&activity.replayAvailable&&y>=584&&y<644){
            if(x<336)activity.playReplay();else if(x<664)activity.pauseReplay();else activity.stopReplay();
        }
        else if(!showMenu&&page==0&&viewportX<72&&y<76)menuExpanded=true;
        else if(page==0&&y<=70&&x>=648&&x<805)select(3);
        else if(y<=76&&x>=805)activity.choose();
        else if(page==7){
            if(y>=134&&y<542){int k=offset*8+(int)((y-134)/51);if(k<logNames.length)logSelection=k;}
            else if(y>=78&&y<134&&x>=780)activity.logOptions();
            else if(y>=552&&y<610){if(x<254)activity.replaySelected();else if(x<500)activity.openExternal();
                else if(x<744)activity.exportSelected();else activity.advisorSelected();}
            else if(y>=614){offset=Math.max(0,Math.min(limit,offset+(x>500?1:-1)));}
        }else if(page==8){
            if(y>=526&&y<586)advisorPage=Math.max(0,Math.min(limit,advisorPage+(x>500?1:-1)));
            else if(y>=609){if(x<330)activity.logsMenu();else if(x<650)activity.copyAdvisor();else activity.googleAdvisor();}
        }
        else if(page==9&&y>=538){if(y<604)activity.chooseLogDestination();
            else if(x<358)activity.choose();else if(x<606)activity.spec();else activity.updateApp();}
        else if(page==10&&y>=600){if(x<490)activity.updateApp();else activity.openContributors();}
        else if(page==1&&y>=590)select(3);
        else if(!isObd()&&page==5&&y>=80&&y<=145)metric=Math.min(3,(int)x/244);
        else if(limit>0 && (Math.abs(y-startY)>45||y>=601)){
            boolean next=Math.abs(y-startY)>45?y<startY:x>500;
            offset=Math.min(limit,Math.max(0,offset+(next?1:-1)));
        }else if(page==3&&!isObd()&&y>=129&&y<593){
            JSONArray row=array("dtcs").optJSONArray(offset*8+(int)((y-129)/58));
            if(row!=null){
                String note=row.optInt(4)==0?"Not seen in this recording.":
                        "First observation\n"+row.optString(5)+"\n\nReported in "+row.optInt(4)+" of "+values.optInt("frames")+" frames.";
                new android.app.AlertDialog.Builder(activity).setTitle("DTC "+row.optString(0)+" / "+row.optString(1))
                    .setMessage(source+"   "+values.optString("stream")+"   "+row.optString(2)+"\n\n"+note)
                    .setPositiveButton("Close",null).show();
            }
        }else if(page==0&&!showMenu){}
        else if(page==0||page==1)performClick();
        invalidate();
        return true;
    }
    @Override public boolean performClick(){
        super.performClick();
        select(page==0?1:0);
        return true;
    }
}
