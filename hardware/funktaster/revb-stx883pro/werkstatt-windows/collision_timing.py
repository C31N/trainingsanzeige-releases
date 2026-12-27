"""Read-only CRC-timing overlap model for workshop IQ captures.
A projected window is not a decoded telegram or a measured RF collision.
"""
from pathlib import Path
import bisect,collections,hashlib,math,statistics
from rf import analyze_file
# Documented N9 telegram approximately 25 ms. Model only, not a measured per-frame duration.
DURATION_NOMINAL=.025; DURATION_MIN=.024; ANCHOR_TOLERANCE=.002

def _frames(rows):
    seen=set(); result=[]
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=4:raise ValueError('Ungültiger Telegrammdatensatz')
        t,i,event,rep=row
        if type(t) not in (int,float) or not math.isfinite(t) or t<0 or any(type(v) is not int for v in (i,event,rep)) or not(1<=i<=255 and 0<=event<=255 and 0<=rep<=3):raise ValueError('Ungültige Zeit, ID, Ereignis oder Wiederholung')
        value=(float(t),i,event,rep)
        if value in seen:continue
        seen.add(value);result.append(value)
    return sorted(result)

def _groups(rows):
    result=collections.defaultdict(list)
    for t,i,event,repeat in _frames(rows):
        groups=result[i];g=groups[-1] if groups else None
        if g is None or g['event']!=event or t-g['last']>1.3:
            g={'event':event,'last':t,'ends':{},'ambiguous':False};groups.append(g)
        if repeat in g['ends'] and abs(g['ends'][repeat]-t)>.015:g['ambiguous']=True
        else:g['ends'].setdefault(repeat,t)
        g['last']=t
    for groups in result.values():
        for g in groups:
            seq=sorted(g['ends']);g['ambiguous'] |= any(g['ends'][a]>=g['ends'][b] for a,b in zip(seq,seq[1:]))
    return result

def _profiles(references):
    profiles={}
    for rows in references:
        groups=_groups(rows)
        if len(groups)!=1:raise ValueError('Jede Einzelaufnahme muss genau eine CRC-bestätigte ID enthalten.')
        i,events=next(iter(groups.items()))
        if i in profiles:raise ValueError(f'ID {i} wurde als Einzelaufnahme mehrfach ausgewählt.')
        complete=[g for g in events if set(g['ends'])==set(range(4)) and not g['ambiguous']]
        if len(complete)<3:raise ValueError(f'ID {i}: mindestens drei vollständige Einzelereignisse erforderlich.')
        offsets=[]
        for k in range(3):
            v=[g['ends'][k+1]-g['ends'][k] for g in complete]
            offsets.append({'minimum':min(v),'median':statistics.median(v),'maximum':max(v)})
        profiles[i]={'id':i,'complete_reference_events':len(complete),'all_reference_events':len(events),'offsets':offsets}
    if not profiles:raise ValueError('Keine Einzelaufnahmen vorhanden.')
    return profiles

def _predict(rep,anchor,t,offsets):
    segment=offsets[min(rep,anchor):max(rep,anchor)]
    lo=sum(x['minimum'] for x in segment);mid=sum(x['median'] for x in segment);hi=sum(x['maximum'] for x in segment)
    return (t-hi,t-mid,t-lo) if rep<anchor else (t+lo,t+mid,t+hi)

def diagnose(references,combined):
    profiles=_profiles(references);all_frames=_frames(combined);groups=_groups(all_frames)
    if len(groups)<2:raise ValueError('Gemeinsame Aufnahme muss mindestens zwei CRC-bestätigte IDs enthalten.')
    ends=[r[0] for r in all_frames];rows=[];skipped=[];counts=[]
    for i,events in sorted(groups.items()):
        counts.append({'id':i,'events':len(events),'frames':sum(len(g['ends']) for g in events),'complete_events':sum(set(g['ends'])==set(range(4)) and not g['ambiguous'] for g in events)})
        for g in events:
            absent=sorted(set(range(4))-set(g['ends']))
            if not absent:continue
            if i not in profiles or g['ambiguous']:
                skipped.append({'id':i,'event':g['event'],'missing_repeats':absent,'reason':'Keine Einzelreferenz' if i not in profiles else 'Mehrdeutige CRC-Zeitfolge'});continue
            profile=profiles[i]
            for rep in absent:
                predictions=[_predict(rep,k,t,profile['offsets']) for k,t in g['ends'].items()]
                # Reject divergent timing rather than inventing a precise collision window.
                low=max(x[0]-ANCHOR_TOLERANCE for x in predictions);high=min(x[2]+ANCHOR_TOLERANCE for x in predictions)
                if low>high:
                    skipped.append({'id':i,'event':g['event'],'missing_repeats':[rep],'reason':'Referenz und beobachtete Wiederholungen passen zeitlich nicht zusammen'});continue
                closest=min(g['ends'],key=lambda k:(abs(rep-k),k));elo,expected,ehi=_predict(rep,closest,g['ends'][closest],profile['offsets']);elo-=ANCHOR_TOLERANCE;ehi+=ANCHOR_TOLERANCE
                overlaps=[]
                first=bisect.bisect_left(ends,elo-DURATION_NOMINAL-.001);last=bisect.bisect_right(ends,ehi+DURATION_NOMINAL+.001)
                for t,j,ev,repeat in all_frames[first:last]:
                    if j==i:continue
                    nominal=max(0.,min(expected,t)-max(expected-DURATION_NOMINAL,t-DURATION_NOMINAL))
                    conservative=max(0.,min(elo,t)-max(ehi-DURATION_MIN,t-DURATION_MIN))
                    if nominal>0:overlaps.append({'id':j,'event':ev,'repeat':repeat,'other_crc_end_s':round(t,6),'estimated_overlap_ms':round(nominal*1000,3),'conservative_model_ms':round(conservative*1000,3)})
                rows.append({'id':i,'event':g['event'],'repeat':rep,'expected_end_s':round(expected,6),'expected_end_range_s':[round(elo,6),round(ehi,6)],'overlaps':overlaps,'crc_confirmed':False})
    return {'version':1,'rx_only':True,'model_only':True,'actual_missing_sender_crc_confirmed':False,'not_loss_rate':True,'reference_profiles':list(profiles.values()),'observed':counts,'missing_repeat_windows':rows,'unresolved':skipped,'overlap_candidates':sum(bool(r['overlaps']) for r in rows),'assumptions':{'nominal_frame_ms':25,'minimum_model_ms':24,'anchor_tolerance_ms':2,'reference_requires_complete_events':3,'note':'Zeitmodell, kein HF-/CRC-Nachweis für fehlende Pakete. Vollständig unbekannte Drücke sind nicht rekonstruierbar.'}}

def _sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def diagnose_files(reference_paths,combined_path):
    refs=[Path(p).resolve(strict=True) for p in reference_paths];joint=Path(combined_path).resolve(strict=True)
    if not 1<=len(refs)<=9 or len(set(refs+[joint]))!=len(refs)+1:raise ValueError('Eine bis neun unterschiedliche Einzelaufnahmen und eine gemeinsame Aufnahme auswählen.')
    snapshots=[];frames=[]
    for path in refs+[joint]:
        if not path.is_file() or path.suffix.lower() not in ('.iq','.bin') or not path.stat().st_size or path.stat().st_size%20:raise ValueError('Unvollständige oder ungeeignete HackRF-IQ-Datei.')
        before=_sha(path);counter=analyze_file(path);after=_sha(path)
        if before!=after:raise ValueError('Eine Quelldatei wurde während der Auswertung verändert.')
        snapshots.append({'file':path.name,'bytes':path.stat().st_size,'sha256':before});frames.append(counter.frames)
    result=diagnose(frames[:-1],frames[-1]);result['inputs']={'single':snapshots[:-1],'combined':snapshots[-1]};return result
