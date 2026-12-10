from humanity_timeline import *
h=HumanityTimeline()
for key in ('baseline','promise','after','cost'):
    h.add_evidence(Evidence(key,'synthetic:'+key,True))
for key,stage,value,day in [('baseline',Stage.BASELINE,True,1),('promise',Stage.DECLARATION,True,2),('after',Stage.IMMEDIATE,False,3)]:
    h.add_observation(Observation(key,'voice','continuity','user',Perspective.USER,stage,value,key,f'2026-12-{day:02}T00:00:00Z','voice-test'))
h.add_contribution(Contribution('voice','user',Perspective.USER,'cost',costs=('context reconstruction',),power='none',exposure='high'))
print(h.to_json('voice',[Claim('voice','continuity','voice-test','user',Perspective.USER,continuity=True)]))