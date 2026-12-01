import re
import subprocess
import unittest
from pathlib import Path

class RankingTests(unittest.TestCase):
    def test_two_hour_window(self):
        page=Path(__file__).with_name("catalogue-template.html").read_text()
        code="\n".join(line for line in page.splitlines() if line.startswith(("const isArchived =","const dataAge =","const fresh =","const noTrades =","const changeAge =","const movement =","const currentMovement =")))
        subprocess.run(["node","-e",code+"""
const assert=require('node:assert/strict');
const now=200000;
const t={asOf:now-5400,changeAt:now-5400,change:237,partial:false,cached:true,sourceMissing:true};
assert.equal(movement(t,now),true);
assert.equal(movement({...t,changeAt:now-7200},now),true);
assert.equal(movement({...t,changeAt:now-7201},now),false);
assert.equal(movement({...t,asOf:now,changeAt:now-7201,changeCached:true},now),false);
assert.equal(movement({...t,partial:true,changeCached:true},now),true);
assert.equal(movement({...t,change:null},now),false);
assert.equal(movement({...t,noTrades24h:true},now),false);
assert.equal(movement({...t,repo:'UTON'},now),false);
assert.equal(movement({...t,archived:true},now),false);
"""],check=True)
