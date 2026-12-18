"""Local CSV export with elapsedVideoTimeRatio,audienceWatchRatio from YouTube Analytics."""
import csv,math,sys
def drops(rows):
 points=[(float(r['elapsedVideoTimeRatio']),float(r['audienceWatchRatio'])) for r in rows]
 if len(points)<2 or any(not(0<=t<=1 and math.isfinite(y) and y>=0) for t,y in points) or any(a[0]>=b[0] for a,b in zip(points,points[1:])):raise ValueError('Need ordered retention observations')
 return sorted([(round((y-z)*100,4),t,u) for (t,y),(u,z) in zip(points,points[1:]) if y>z],reverse=True)
if __name__=='__main__':
 with open(sys.argv[1],encoding='utf-8-sig') as f:print(drops(csv.DictReader(f))[:5])
