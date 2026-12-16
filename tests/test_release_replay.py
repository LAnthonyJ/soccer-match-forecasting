from datetime import datetime, timezone, timedelta
from unittest import TestCase
from unittest.mock import Mock
import numpy as np
from epl_agent import evidence, observations
from epl_agent.market import canonical, digest
from research import draw


class AliasTests(TestCase):
    def test_inventory_with_old_registration_and_new_receipt(self):
        reg = {"model":"test"}
        created = "2026-11-25T12:00:00Z"
        data = dict.fromkeys(evidence.SUMMARY_KEYS)
        data.update(protocol_hash=digest(reg),id="game",a=[.4,.3,.3])
        def comment(number, header, body):
            return dict(id=number,html_url=evidence.CURRENT+"#issuecomment-"+str(number),
                        author_association="OWNER",created_at=created,updated_at=created,user={"id":8},
                        body="EPL T-24h · SHA-256\n\n"+header+" "+digest(body)+"\n"+canonical(evidence._summary(body) if header=="forecast" else body))
        reg_doc = comment(7161679173,"protocol",reg)
        pred = comment(999,"forecast",data)
        session = Mock()
        repo = {"private":False,"id":1285985718}
        issue = {"id":6603713915,"html_url":evidence.CURRENT}
        def get(url, **opts):
            obj = [reg_doc,pred] if url.endswith("/comments") else issue if url.endswith("/1") else repo
            resp = Mock(status_code=200)
            resp.json.return_value = obj
            return resp
        session.get.side_effect = get
        old = evidence.OLD+"#issuecomment-7161679173"
        ledger = dict(registration=reg,registration_evidence={"url":old,"at":created},
                      records=[dict(id="game",payload=data,hash=digest(data),evidence=pred["html_url"],witnessed=created)])
        def check():
            return evidence.audit_public(ledger,session,expected_issue=evidence.CURRENT)
        result = check()
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["registration_evidence"]["url"],old)
        for obj,key in ((repo,"id"),(issue,"id"),(pred,"id"),(pred["user"],"id")):
            obj[key]+=1
            self.assertFalse(check()["ok"])
            obj[key]-=1
        pred["body"]+="x"
        self.assertFalse(check()["ok"])
        pred["body"]=pred["body"][:-1]
        ledger["records"].clear()
        self.assertFalse(check()["ok"])
        self.assertNotEqual(evidence.issue_of(evidence.OLD+"#issuecomment-999"),evidence.CURRENT)

    def test_observation_windows(self):
        now=datetime.now(timezone.utc)
        k=(now+timedelta(hours=1,minutes=3)).isoformat()
        m=dict(id="a",kickoff_utc=k,schedule_revision=2)
        r=dict(id="a",kickoff=k,revision=2,hours=1,model_version="m",observed=now.isoformat(),a=[.3,.4,.3])
        observations.validate([r],now,[m],"m")
        for bad in [dict(hours=24),dict(hours=72),dict(revision=1),dict(a=[1,1,1]),dict(token="x")]:
            with self.assertRaises(ValueError):
                observations.validate([{**r,**bad}],now,[m],"m")

    def test_grid_mass_and_fallback(self):
        a=[.3,.25,.45]
        self.assertEqual(draw.calibrate(a,None),a)
        self.assertEqual(draw.calibrate([0,1,0],[1,1]),[0,1,0])
        b=draw.calibrate(a,[.2,1])
        self.assertAlmostEqual(b[0]/b[2],a[0]/a[2])
        g,x=draw.score_grid([[.2,.45],[.3,.05]],[.2,1])
        self.assertAlmostEqual(g.sum(),1)
        self.assertAlmostEqual(np.trace(g),b[1])
        self.assertAlmostEqual(x[0],g[1].sum())

    def test_later_labels_are_never_used_for_fitting(self):
        rows=[dict(season=str(y),id=str(i),probs={"a":[.4,.23,.37]},actual="D")
              for y in range(2015,2019) for i in range(380)]
        cutoff=datetime(2018,8,1,tzinfo=timezone.utc)
        source=Mock()
        def label(key,t):
            assert t==cutoff
            return {"hg":1,"ag":int(int(key)%4==0)}
        source.score.side_effect=label
        v=draw.fit(rows,source,2018,cutoff)
        self.assertIsNotNone(v)
        self.assertEqual(source.score.call_count,1140)
        for r in rows:
            r["actual"]="A"
        self.assertEqual(v,draw.fit(rows,source,2018,cutoff))
        self.assertIsNone(draw.fit(rows[:10],source,2018,cutoff))
