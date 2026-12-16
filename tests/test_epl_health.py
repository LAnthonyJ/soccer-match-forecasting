import unittest
from datetime import datetime, timezone, timedelta
from scripts.epl_health import check


class Health(unittest.TestCase):
    def test_age_separate_from_scores(self):
        now = datetime.now(timezone.utc)
        board = dict(updated_at=now.isoformat(),heartbeat_at=now.isoformat(),
                     openfootball_last_success=now.isoformat(),latest_confirmed_score_date="2002-01-01")
        def run(**kw):
            return check(now,{**board,**kw},"a","a","a","b","b")
        self.assertFalse(run())
        self.assertTrue(run(updated_at=(now-timedelta(hours=7)).isoformat()))
        self.assertIn("Historical mode",run(updated_at=(now-timedelta(hours=25)).isoformat()))
        self.assertTrue(run(source_conflicts=1))
        self.assertTrue(run(openfootball_last_success=None))
        self.assertFalse(run())
