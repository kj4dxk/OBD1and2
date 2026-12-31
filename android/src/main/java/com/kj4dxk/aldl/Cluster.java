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
    private final String[] pages={"Gauges","Sensors","Connection"};
    private final String[] keys={"rpm","mph","coolant","volts","map","throttle","oxygen","iac","int","blm","knock","cross"};
    private final String[] labels={"Engine","Speed","Coolant","Battery","MAP","Throttle","Oxygen","IAC","Integrator","Block learn","Knocks","O2 crosses"};
    private final String[] units={"rpm","mph","°F","V","kPa","%","V","steps","","","",""};
    JSONObject values = new JSONObject(), counters = new JSONObject();
    String source="WAITING", status="Starting decoder";
    int page;
    long last;
    private float scale, left, top;

    Cluster(Dashboard context) {
        super(context);
        activity=context;
        setClickable(true);
        setContentDescription("ALDL dashboard. Tap readings to change page, Source to choose a cable or log.");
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

    private void dial(Canvas c,int index,float x,int color,float maximum) {
        float y=235, r=135;
        float ratio=(float)Math.min(1,Math.max(0,values.optDouble(keys[index],0)/maximum));
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(16);
        p.setColor(LINE);
        c.drawArc(x-r,y-r,x+r,y+r,140,260,false,p);
        p.setColor(color);
        c.drawArc(x-r,y-r,x+r,y+r,140,260*ratio,false,p);
        p.setStrokeWidth(2);
        for(int i=0;i<=20;i++){
            double angle=Math.toRadians(140+13*i);
            float a=(float)Math.cos(angle), b=(float)Math.sin(angle);
            float end=i%5==0?108:116;
            p.setColor(i%5==0?WHITE:GRAY);
            c.drawLine(x+a*123,y+b*123,x+a*end,y+b*end,p);
        }
        p.setStyle(Paint.Style.FILL);
        p.setColor(color);
        double angle=Math.toRadians(140+260*ratio);
        if(values.has(keys[index])) c.drawCircle(x+r*(float)Math.cos(angle),y+r*(float)Math.sin(angle),11,p);
        text(c,labels[index],x,206,23,GRAY,163,true);
        text(c,value(index),x,273,64,WHITE,185,true);
        text(c,units[index],x,312,22,color,110,true);
        text(c,"0",x-103,364,19,GRAY,60,true);
        text(c,Integer.toString((int)maximum),x+103,364,19,GRAY,70,true);
    }

    private void cell(Canvas c,int i,int column,int row,boolean strip){
        int x=16+column*244,y=strip?385:85+row*136;
        box(c,x,y,236,strip?94:126,PANEL);
        JSONObject notes=values.optJSONObject("notes");
        String note=notes==null?"":notes.optString(keys[i],"");
        int tint=i==5 && values.has("tpsColor") ? Color.parseColor(values.optString("tpsColor")) : GRAY;
        text(c,labels[i],x+16,y+29,21,GRAY,203,false);
        if(!strip && !note.isEmpty()) text(c,note,x+16,y+49,17,tint,203,false);
        text(c,value(i),x+15,y+(strip?76:93),strip?38:44,WHITE,134,false);
        text(c,units[i],x+160,y+(strip?74:91),22,BLUE,68,false);
    }

    private void detail(Canvas c,int row,String label,String val) {
        int y=86+row*50;
        box(c,16,y,968,46,PANEL);
        text(c,label,30,y+31,21,GRAY,194,false);
        text(c,val,242,y+31,23,WHITE,725,false);
    }

    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        c.drawColor(BG);
        scale=Math.min(getWidth()/1000f,getHeight()/560f);
        left=(getWidth()-1000*scale)/2; top=(getHeight()-560*scale)/2;
        c.save(); c.translate(left,top); c.scale(scale,scale);
        double age=(SystemClock.elapsedRealtime()-last)/1000.0;
        if(source.equals("LIVE") && age>=5) source="STALE";
        int state=source.equals("LIVE")?GREEN:AMBER;
        text(c,"OBD1and2",20,48,32,WHITE,177,false);
        text(c,source,218,46,23,state,120,false);
        text(c,values.optString("stream","ALDL 160"),360,46,23,BLUE,150,false);
        String info=source.equals("LIVE")||source.equals("STALE")
                ?String.format(Locale.US,"%.1f s   /   %s Hz",age,source.equals("LIVE")?values.optString("hz","—"):"0")
                :values.optString("loop","")+(values.has("loop")?" loop":"");
        text(c,info,535,46,22,GRAY,265,false);
        box(c,811,6,173,64,GREEN);
        text(c,"Source",898,46,25,BG,150,true);
        if(page==0){
            dial(c,0,171,GREEN,6000);
            dial(c,1,500,BLUE,120);
            dial(c,2,829,AMBER,300);
            for(int i=0;i<4;i++) cell(c,i+3,i,0,true);
        }else if(page==1){
            for(int i=0;i<12;i++) cell(c,i,i%4,i/4,false);
        }else{
            detail(c,0,"Input",status);
            detail(c,1,"Stream / PROM",values.optString("stream","Auto A058 / A179")+"   /   "+values.optString("prom","—"));
            detail(c,2,"UART samples",counters.optString("samples","0")+"      Confirming "+counters.optString("verifying","0")+" / 3");
            detail(c,3,"Frames",counters.optString("count","0")+" accepted     "+counters.optString("bad","0")+" invalid length");
            detail(c,4,"Loop",values.optString("loop","—"));
            JSONArray codes=values.optJSONArray("codes");
            detail(c,5,"Trouble codes",codes==null?"—":codes.length()==0?"None reported":codes.toString());
            detail(c,6,"Log",values.optString("log","No active recording"));
            detail(c,7,"Frame (hex)",values.optString("raw","—"));
        }
        for(int i=0;i<3;i++){
            box(c,16+325*i,492,317,62,i==page?LINE:PANEL);
            text(c,pages[i],174+325*i,532,24,i==page?GREEN:GRAY,280,true);
        }
        c.restore();
        postInvalidateDelayed(500);
    }

    @Override public boolean onTouchEvent(MotionEvent event) {
        if(event.getAction()==MotionEvent.ACTION_UP && scale>0){
            float x=(event.getX()-left)/scale,y=(event.getY()-top)/scale;
            if(x<0||x>=1000||y<0||y>=560) return true;
            if(y<=76&&x>=805) activity.choose();
            else if(y>=485) page=Math.min(2,Math.max(0,(int)((x-12)/325)));
            else performClick();
            invalidate();
        }
        return true;
    }
    @Override public boolean performClick() {
        super.performClick();
        page=(page+1)%3;
        invalidate();
        return true;
    }
}
