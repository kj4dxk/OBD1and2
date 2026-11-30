"""Display-only spelling/capitalization; raw fields and log/MQTT keys stay stable."""
import re

ACRONYMS=set('ADU AF AIR ALDL BAT BLM BPW CAL CL COP2 CT DC DRP ECM EECC EGR EGRDC ESC EST FP FPR GM IAC IAT ID IFR INT IRQ ISC LV8 MAF MAL MAP MAT MC MCU MPH O2 O2AVG OL OLDPA3 PE PROM PROMID PS RPM SAP SAREF TACH TCC TPS VATS VSS'.split())
MINOR=set('a an and as at but by for from in into of on or the to vs with without'.split())
FORCE_ACRONYMS=ACRONYMS-{'AIR','AF','CAL','CL','OL','PE','MC','PS','ID','BAT','MAL','SAP'}
UNITS={'ms':'ms','kPa':'kPa','mV':'mV','V':'V'}

def full_label(text):
    text=text.replace('_',' ')
    for old,new in [('occured','occurred'),('faliure','failure'),('vaccum','vacuum')]:
        text=re.sub(r'\b'+old+r'\b',new,text,flags=re.I)
    text=re.sub(r'\bflag\b','',text,flags=re.I)
    text=' '.join(text.split())
    matches=list(re.finditer(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?",text))
    index=0
    def capitalize(match):
        nonlocal index
        word=match.group();position=index;index+=1
        if word in UNITS:return UNITS[word]
        if word in ACRONYMS or word.upper() in FORCE_ACRONYMS:return word.upper()
        if any(c.isdigit() for c in word):return word
        if len(word)==1 and word.isupper() and (
            text[max(0,match.start()-1):match.start()]=='/' or text[match.end():match.end()+1]=='/'):
            return word
        if word.lower() in MINOR and position not in (0,len(matches)-1):return word.lower()
        return word.capitalize()
    text=re.sub(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?",capitalize,text)
    if text.count('(')>text.count(')'):text+=')'*(text.count('(')-text.count(')'))
    return text

SHORT_NAMES={
    'speed':'Speed','knock cnt':'Knock Counter','knock counter':'Knock Counter',
    'o2 cnt':'O2 Counter','rich / lean counter':'Rich / Lean Counter',
    'idle rpm':'Idle RPM','scaled tps':'Scaled TPS','advance':'Advance',
    'load':'Load','volt':'Volt','level':'Level','baro':'BARO',
}

def short_label(text):
    text=' '.join(text.replace('_',' ').split())
    return SHORT_NAMES.get(text.casefold(),full_label(re.sub(r'\bCNT\b','Counter',text)))
