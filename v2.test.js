const test=require('node:test'),assert=require('node:assert/strict'),M=require('./core.js'),V=require('./v2.js');
test('v1 migration preserves all records and graph',()=>{let s=M.seed();s.items[0].links=[s.items[1].id];M.connect(s,s.nodes[0].id,s.nodes[1].id);assert.deepEqual(V.migrate(s),{version:2,workspace:s,revisions:[]})});
test('unknown versions and malformed revisions rejected',()=>{assert.throws(()=>V.migrate({version:99}));assert.throws(()=>V.migrate({version:2,workspace:M.seed(),revisions:[{}]}))});
test('Markdown splitting preserves blank and trailing lines',()=>{let s='a\n\n# b\n';assert.equal(V.join(V.split(s)),s)});
test('block type conversion and checked task recognition',()=>{assert.equal(V.typeOf('- [x] task'),'task');assert.equal(V.changeType('- [x] task','heading'),'# task')});
test('undo redo and branching',()=>{let s=M.seed(),h=V.history(s),n=structuredClone(s);n.items[0].body='changed';assert.equal(h.record(n),true);assert.deepEqual(h.undo(),s);assert.deepEqual(h.redo(),n);h.undo();n.items[0].body='other';h.record(n);assert.equal(h.canRedo(),false)});
test('checkpoint survives roundtrip and is independent',()=>{let e=V.migrate(M.seed()),c=V.checkpoint(e,'initial');e.workspace.items[0].body='later';assert.notEqual(c.revisions[0].workspace.items[0].body,'later');assert.deepEqual(V.migrate(JSON.parse(JSON.stringify(c))),c)});
test('revision capacity rejects instead of silently deleting',()=>{let e=V.migrate(M.seed());for(let i=0;i<20;i++)e=V.checkpoint(e,'test');assert.throws(()=>V.checkpoint(e,'overflow'))});
test('zoom anchored and bounded',()=>{assert.deepEqual(V.zoomAt(1,2,100,100,50,50),{zoom:2,left:250,top:250});assert.equal(V.zoomAt(1,50,0,0,0,0).zoom,2)});
