"""G9 · Beispiel, Antwortgrenzen und Offline-Export."""
from contextlib import redirect_stdout
import io
from unittest import TestCase
from unittest.mock import patch

from genesis.goal_lab import observations, play, story


class GoalLab(TestCase):
    def test_teaching_pair(self):
        a,b=[story("00",observations("10:1"),table) for table in (5,4)]
        self.assertEqual(a["history"],b["history"])
        for story_data,letter,result in ((a,"",True),(b,"A",False)):
            routes=story_data["routes"]
            self.assertEqual(len(routes["pass"]),1)
            self.assertEqual(routes["pass"][0]["switches"],"A")
            test,plan=routes["short"]
            self.assertEqual((test["question"],test["result"]),("00",result))
            self.assertEqual((plan["switches"],plan["left"]),(letter,4))
            self.assertEqual(routes["explain"][-1]["left"],1)

    def test_io(self):
        with patch("builtins.input",return_value="1") as ask, redirect_stdout(io.StringIO()) as stream:
            play("00","10:1","short")
            ask.assert_called_once()
            self.assertIn("Ziel 00",stream.getvalue())
        with self.assertRaises(ValueError):
            observations("00:2")
        with self.assertRaises(ValueError):
            story("00",observations("10:0"),5)
        with redirect_stdout(io.StringIO()) as result:
            play("00","00:0;01:0;10:0;11:0","short")
            self.assertIn("Keine passende Türregel",result.getvalue())
