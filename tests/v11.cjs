const vm=require('vm'),fs=require('fs'),assert=require('assert')
const ctx=vm.createContext({})
vm.runInContext(fs.readFileSync('public/v11.js','utf8'),ctx)
const sample='1. SCENE 1\nDURATION: 12 секунд\nVISUAL: Phone\nCAMERA: Zoom\nNARRATION: Сәлем, әлем.\nSOUND: Ping\n\n2. SCENE 2\nDURATION: 15 секунд\nVISUAL: Store\nNARRATION: Test text\n'
ctx.sample=sample
const plan=vm.runInContext('v11Parse(sample)',ctx)
assert.equal(plan.length,2);assert.equal(plan[0].sec,12);assert.equal(plan[0].visual,'Phone');assert.equal(plan[0].narration,'Сәлем, әлем.')
const cues=vm.runInContext("v11Cues('one two three',12)",ctx)
assert.equal(cues[0].start,0);assert.equal(cues.at(-1).end,12)
console.log('V11 storyboard and timing OK')
