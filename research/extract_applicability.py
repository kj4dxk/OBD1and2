"""Extract factual application rows from WinALDL's supported-ECM page.

Input is a local copy of http://winaldl.joby.se/aldldata.htm, not a runtime fetch.
Preserve the author's application text and qualifications in the chooser.
"""
import re,html,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
text=(ROOT/'research/winaldl-applicability.html').read_text()
mapping={1:0,2:2,3:3,4:4,5:12,6:13,8:1,9:7,10:8,11:9,12:10,13:11,15:5,16:6}
records=[];notes={}
for i,row in enumerate(re.findall(r'<tr align=.?left.?>(.*?)</tr>',text,re.S|re.I)):
    if i not in mapping:continue
    index=mapping[i]
    # The original 1226026 row omits its closing TD.
    cell=re.split(r'<td[^>]*>',row,flags=re.I)[2]
    cell=re.sub(r'</?td[^>]*>','',cell,flags=re.I)
    plain=html.unescape(re.sub(r'<[^>]+>','\n',cell))
    lines=[' '.join(l.split()) for l in plain.splitlines() if l.strip()]
    notes[str(index)]='\n'.join(lines)
    stream='';previous_header=False
    for line in lines:
        if re.match(r'A\d+',line):
            stream=stream+' / '+line if previous_header else line
            previous_header=True;continue
        previous_header=False
        engine=re.search(r'(\d\.\d)\s*(?:[lL]|V[468]|L[468]|CARB|SFI|MPFI|PFI|CFI|TBI)',line)
        if not engine:continue
        years=set()
        for m in re.finditer(r'(?<![A-Za-z0-9])((?:19)?[89]\d)(?:\s*-\s*((?:19)?[89]\d))?(?![A-Za-z0-9])',line):
            start=int(m[1]);start=start+1900 if start<100 else start
            end=int(m[2]) if m[2] else start;end=end+1900 if end<100 else end
            years.update(range(start,end+1))
        for year in sorted(years):
            records.append(dict(year=str(year),engine=engine[1]+'L',description=line+(' - '+stream if stream else ''),index=index))
(ROOT/'g2500_aldl/applicability.json').write_text(json.dumps(dict(source='https://winaldl.joby.se/aldldata.htm',applications=records,notes=notes),indent=2))
print(len(records),'year/engine/application choices')
