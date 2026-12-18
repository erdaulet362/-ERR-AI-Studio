"""Reject ungrounded drafts. The editor always approves the final line."""
from pathlib import Path
import subprocess,re,json
base=Path(__file__).resolve().parents[1]
def valid(s):
 return bool(re.fullmatch(r"(How|Can|What|Why) [a-z ,']{8,85}\?",s) and re.search(r"\bstar\b",s) and re.search(r"\b(lake|water)\b",s) and not re.search(r"\b(reflection|reflected|firefly|dies|disappears)\b",s))
if __name__=='__main__':
 assert not valid((base/'checks/draft.txt').read_text())
 assert not valid('How can Alex rescue the star in the lake?')
 assert not valid('Can a star in a lake be a reflection?')
 brief='Write a single short question about rescuing a star in a lake. Start with How. No names. End with a question mark. Use the words star and lake.'
 p=subprocess.run([base/'tools/draft',brief],capture_output=True,text=True,check=True,timeout=60)
 s=p.stdout.split('[end of text]')[0].strip().strip('"')
 result=dict(draft=s,format_pass=valid(s),publish=False,needs_editor=True)
 (base/'checks/teaser.json').write_text(json.dumps(result,indent=2))
 print(result)
