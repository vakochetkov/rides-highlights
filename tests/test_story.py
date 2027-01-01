import json
import shutil
import subprocess
import unittest
from story_review import ROOT, assemble, role


def row(t, tier=1, method='pass', title='Traffic'):
    return dict(a=t,b=t+10,t=t+5,method=method,title=title,tier=tier,families=2)


class Story(unittest.TestCase):
    def test_sequence_beats_budget(self):
        items=[row(150,0,'anchor','At hotel'),row(0,0,'edge'),row(100,0,'extra-fuel'),row(98),row(145)]
        self.assertEqual([r['a'] for r in assemble(items,164)],[0,100,150])
        with self.assertRaises(ValueError):assemble([row(0,0),row(5,0)],100)

    def test_cluster_without_filling_empty_road(self):
        items=[row(0,0),row(100),row(110),row(114),row(130),row(1800,1,'classic','Technical pick'),row(3500,0)]
        story=assemble(items,3600)
        self.assertEqual([r['a'] for r in story if not r['tier']],[0,100,110,130,3500])
        self.assertEqual([r['a'] for r in story if r['tier']],[1800])
        self.assertEqual(role(row(0,0,'extra-pull','Low-speed pull')),'Riding & action')
        self.assertEqual(role(row(0,0,'anchor','Back at the hotel')),'Diary & stops')

    @unittest.skipUnless(shutil.which('node'),'Node needed for browser-state check')
    def test_manual_page(self):
        template=(ROOT/'mark.template.html').read_text(encoding='utf8')
        payload=dict(key='trial',day='20260621',length=492.6,origin=13755,media='continuous.mp4',file='source.mp4')
        body=template.split('<script>')[1].split('</script>')[0].replace('/*DATA*/',json.dumps(payload))
        harness="""
const assert=require('node:assert/strict'),nodes={},store={};
function element(){return {readyState:1,currentTime:0,style:{},items:[],append(...a){this.items.push(...a)},
 replaceChildren(){this.items=[]},setAttribute(){},click(){if(!this.disabled)this.onclick()},blur(){}}}
const document={getElementById:id=>nodes[id]??=element(),createElement:element}, Option=function(){};
const localStorage={getItem:k=>store[k],setItem:(k,v)=>store[k]=v};
"""
        checks="""
v.currentTime=12.32;document.onkeydown({key:'m',target:{tagName:'BODY'},preventDefault(){}});
assert.equal(marks[0].a,13767.32);assert.equal(marks[0].b,null);
v.currentTime=2;$('start').click();v.currentTime=1;$('end').click();assert.equal(marks.length,1);
v.currentTime=6;$('end').click();assert.equal(marks[0].a,13757);assert.equal(marks[0].b,13761);
const saved=backup();assert.equal(store.trial,saved);marks=[];restore(saved);assert.equal(marks.length,2);
const bad=JSON.parse(saved);bad.marks[0].a=0;assert.throws(()=>restore(JSON.stringify(bad)));assert.equal(backup(),saved);
assert.throws(()=>restore(saved.replace('trial','other')));assert.equal(pending,null);
"""
        subprocess.run(['node','-'],input=harness+body+checks,encoding='utf8',check=True,timeout=10)
