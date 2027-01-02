// Exercise every dataset and the timeline controls without network or a browser.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(__dirname + '/../../../docs/fieldtests.html','utf8');
const cells = Object.fromEntries([...html.matchAll(/id="(\w+)"/g)].map(m=>[m[1],{}]));
const ctx=vm.createContext({document:{getElementById:id=>cells[id]}});
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
assert.equal(cells.step.value,24);
assert.ok(cells.change.textContent.includes('-215'));
cells.best.onclick();
assert.ok(cells.change.textContent.includes('+288'));
cells.shift.onclick();
assert.ok(cells.change.textContent.includes('-430'));
for(const m of ['K','B','X']){
    cells.mode.value=m;
    cells.mode.onchange();
    for(const button of ['worst','best']){
        cells[button].onclick();
        assert.equal(cells.many.innerHTML.split('<button').length,401);
        for(let i=1;i<=28;i++){
            cells.step.value=i;
            cells.step.oninput();
            assert.equal(cells.time.innerHTML.split('<button').length,29);
            assert.equal(cells.time.innerHTML.split('class="in ').length,17);
            assert.ok(!cells.explain.innerHTML.includes('undefined'));
        }
    }
}
cells.example.onclick();
assert.ok(cells.legend.textContent.includes('改善 92'));
console.log('viewer controls OK');
