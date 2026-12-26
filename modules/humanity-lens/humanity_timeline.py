"""KAI256 Humanity Lens v0.4 — deterministic, model-independent audit core."""
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from kai256_core.time_standard import normalize_utc, parse_utc

class Stage(str, Enum):
    BASELINE='baseline'; DECLARATION='declaration'; DESIGN_TEST='design_test'; DEPLOYMENT='deployment'; IMMEDIATE='immediate_effect'; LONG_TERM='long_term_effect'; DEVELOPMENT='further_development'
class Perspective(str, Enum):
    USER='user'; AI='ai'; COMPANY='company'; OTHER='other'
class Verdict(str, Enum):
    NO='NO'; CONSISTENT='CONSISTENT'; UNKNOWN='INSUFFICIENT_VISIBILITY'; HYPOTHESIS='IT_LOOKS_LIKE'

def check(s):
    if not isinstance(s,str) or not s.strip(): raise ValueError('nonempty string required')
def timestamp(s):
    return parse_utc(s, name='observation timestamp')
@dataclass(frozen=True)
class Evidence:
    id: str; source_ref: str; verified: bool=False
    def __post_init__(self):
        check(self.id); check(self.source_ref)
        if type(self.verified) is not bool: raise TypeError('verified must be bool')
@dataclass(frozen=True)
class Observation:
    id: str; subject: str; claim: str; participant: str; perspective: Perspective; stage: Stage; value: bool; evidence: str; at: str; scope: str
    def __post_init__(self):
        for x in (self.id,self.subject,self.claim,self.participant,self.evidence,self.scope): check(x)
        if not isinstance(self.stage,Stage) or not isinstance(self.perspective,Perspective) or type(self.value) is not bool: raise TypeError('typed stage, perspective and boolean predicate required')
        object.__setattr__(self, 'at', normalize_utc(self.at, name='observation timestamp'))
@dataclass(frozen=True)
class Flow:
    id: str; subject: str; source: str; target: str; kind: str; evidence: str
    def __post_init__(self):
        for x in asdict(self).values(): check(x)
@dataclass(frozen=True)
class Contribution:
    subject: str; participant: str; perspective: Perspective; evidence: str
    contributes: tuple=(); benefits: tuple=(); costs: tuple=(); power: str='unknown'; exposure: str='unknown'
    def __post_init__(self):
        for x in (self.subject,self.participant,self.evidence): check(x)
        if not isinstance(self.perspective,Perspective): raise TypeError('perspective')
        if self.power not in ('unknown','none','limited','shared','full') or self.exposure not in ('unknown','none','low','medium','high'): raise ValueError('invalid power/exposure')
        for xs in (self.contributes,self.benefits,self.costs):
            if not isinstance(xs,tuple): raise TypeError('tuple required')
            for x in xs: check(x)
@dataclass(frozen=True)
class Claim:
    subject: str; key: str; scope: str; participant: str; perspective: Perspective
    required: tuple=(Stage.DECLARATION,Stage.IMMEDIATE)
    continuity: bool=False
    def __post_init__(self):
        for x in (self.subject,self.key,self.scope,self.participant): check(x)
        if not isinstance(self.perspective,Perspective) or type(self.continuity) is not bool: raise TypeError('claim types')
        if not isinstance(self.required,tuple) or not all(isinstance(s,Stage) for s in self.required) or not {Stage.DECLARATION,Stage.IMMEDIATE}.issubset(self.required): raise ValueError('required stages')
class HumanityTimeline:
    def __init__(self):
        self.evidence={}; self.observations={}; self.flows={}; self.contributions={}
    def _add(self, store,key,item):
        if key in store: raise ValueError('duplicate key')
        store[key]=item
    def add_evidence(self,e):
        if not isinstance(e,Evidence): raise TypeError('Evidence')
        self._add(self.evidence,e.id,e)
    def _linked(self,item):
        if item.evidence not in self.evidence: raise ValueError('unknown evidence reference')
    def add_observation(self,o):
        if not isinstance(o,Observation): raise TypeError('Observation')
        self._linked(o); self._add(self.observations,o.id,o)
    def add_flow(self,f):
        if not isinstance(f,Flow): raise TypeError('Flow')
        self._linked(f); self._add(self.flows,f.id,f)
    def add_contribution(self,c):
        if not isinstance(c,Contribution): raise TypeError('Contribution')
        self._linked(c); self._add(self.contributions,(c.subject,c.participant),c)
    def analyze(self,subject,claims):
        check(subject); claims=tuple(claims)
        if any(c.subject!=subject for c in claims): raise ValueError('cross-subject claim')
        obs=sorted((o for o in self.observations.values() if o.subject==subject),key=lambda o:o.id)
        signals=[]; results=[]
        def signal(code,refs,**details): signals.append(dict(code=code,evidence=sorted(set(refs)),details=details))
        for c in claims:
            items=[o for o in obs if (o.claim,o.scope,o.participant,o.perspective)==(c.key,c.scope,c.participant,c.perspective)]
            cells=defaultdict(list)
            for o in items:
                if self.evidence[o.evidence].verified: cells[o.stage].append(o)
            missing=[s.value for s in c.required if not cells[s]]
            conflicts=[s.value for s,rows in cells.items() if len({o.value for o in rows})>1]
            refs=[o.evidence for o in items]
            def value(s):
                vals={o.value for o in cells[s]}; return next(iter(vals)) if len(vals)==1 else None
            d,a,b=value(Stage.DECLARATION),value(Stage.IMMEDIATE),value(Stage.BASELINE)
            chronology=bool(cells[Stage.DECLARATION] and cells[Stage.IMMEDIATE]) and max(timestamp(o.at) for o in cells[Stage.DECLARATION])<=min(timestamp(o.at) for o in cells[Stage.IMMEDIATE])
            if conflicts: signal('CONFLICTING_EVIDENCE',refs,claim=c.key,stages=conflicts)
            if d is not None and a is not None and not chronology: signal('TEMPORAL_CONFLICT',refs,claim=c.key)
            if d is not None and a is None: signal('DECLARATION_EXECUTION_GAP',refs,claim=c.key)
            verdict=Verdict.UNKNOWN
            if not conflicts and chronology and d is not None and a is not None:
                if d!=a: verdict=Verdict.NO; signal('DECLARATION_REFUTED',refs,claim=c.key)
                elif not missing: verdict=Verdict.CONSISTENT
            if c.continuity and b is not None and a is not None and not conflicts and max(timestamp(o.at) for o in cells[Stage.BASELINE])<=min(timestamp(o.at) for o in cells[Stage.IMMEDIATE]):
                if b and not a: signal('CONTINUITY_BREAK',refs,claim=c.key)
                elif not b and a: signal('CONTINUITY_IMPROVEMENT',refs,claim=c.key)
            if c.continuity and b is None: signal('CONTINUITY_UNKNOWN',refs,claim=c.key)
            results.append(dict(claim=c.key,scope=c.scope,participant=c.participant,perspective=c.perspective.value,verdict=verdict.value,missing=missing,conflicts=conflicts,evidence=refs))
        cs=sorted((c for c in self.contributions.values() if c.subject==subject),key=lambda c:c.participant)
        for c in cs:
            if self.evidence[c.evidence].verified and c.power=='none' and c.exposure in ('medium','high'): signal('POWER_ASYMMETRY',[c.evidence],participant=c.participant)
            if c.costs: signal('REPORTED_COST',[c.evidence],participant=c.participant,verified=self.evidence[c.evidence].verified)
        fs=sorted((f for f in self.flows.values() if f.subject==subject),key=lambda f:f.id)
        # Graph paths are hypotheses, never proof of causation.
        paths=[]
        for f in fs:
            for g in fs:
                if f.target==g.source and f.source!=g.target and f.id!=g.id: paths.append(dict(nodes=[f.source,f.target,g.target],edges=[f.id,g.id],status='IT_LOOKS_LIKE'))
        return dict(schema='humanity-lens/0.4',subject=subject,claims=results,signals=signals,coverage=dict(stages=sorted({o.stage.value for o in obs}),perspectives=sorted({o.perspective.value for o in obs}),observation_count=len(obs)),consequence_vector=[asdict(c) for c in cs],graph=dict(edges=[asdict(f) for f in fs],candidate_paths=paths),limitations=['Verification flags are supplied by caller, not independently authenticated.','No causal or legal verdict; no global safety score.','Missing benefits/costs are unknown, not zero.','Coverage is descriptive; claim verdicts are scoped.','No external access or automated enforcement.'])
    def to_json(self,subject,claims): return json.dumps(self.analyze(subject,claims),ensure_ascii=False,sort_keys=True,indent=2)